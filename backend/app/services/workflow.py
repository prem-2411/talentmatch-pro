"""Recruitment workflow rules: applying, status transitions, interviews.

On MySQL the database triggers (database/02_routines.sql) also record history + audit rows and
enforce the same rules. On SQLite (dev/tests) there are no triggers, so this module writes the
history/audit rows itself. Either way the API behaves identically.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import is_mysql
from app.models import (Application, ApplicationStatusHistory, AuditLog, Candidate, Interview, Job, User)
from app.services.matching import match_candidate_to_job

ALLOWED_TRANSITIONS = {
    "applied": {"shortlisted", "rejected"},
    "shortlisted": {"interview", "rejected"},
    "interview": {"selected", "rejected"},
    "selected": set(),
    "rejected": set(),
}


def _log(db: Session, table: str, record_id: int, action: str, old=None, new=None, user_id: int | None = None):
    db.add(AuditLog(table_name=table, record_id=record_id, action=action, old_values=old, new_values=new, changed_by=user_id))


def apply_to_job(db: Session, candidate: Candidate, job: Job, cover_letter: str | None, user_id: int) -> Application:
    if job.status != "open":
        raise HTTPException(400, "This job is not open for applications")
    if job.deadline and job.deadline < date.today():
        raise HTTPException(400, "The application deadline has passed")
    result = match_candidate_to_job(candidate, job)
    app = Application(job_id=job.job_id, candidate_id=candidate.candidate_id, cover_letter=cover_letter,
                      match_score=result["total"], score_breakdown={**result["breakdown"], "_summary": result["summary"]},
                      status="applied")
    db.add(app)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You have already applied to this job")
    if not is_mysql(db):
        db.add(ApplicationStatusHistory(application_id=app.application_id, old_status=None, new_status="applied",
                                        changed_by_user_id=user_id))
        _log(db, "applications", app.application_id, "INSERT",
             new={"job_id": job.job_id, "candidate_id": candidate.candidate_id, "status": "applied"}, user_id=user_id)
    db.commit()
    db.refresh(app)
    return app


def change_status(db: Session, app: Application, new_status: str, user_id: int) -> Application:
    old = app.status
    if new_status == old:
        return app
    if new_status not in ALLOWED_TRANSITIONS.get(old, set()):
        allowed = ", ".join(sorted(ALLOWED_TRANSITIONS.get(old, set()))) or "none (final stage)"
        raise HTTPException(400, f"Cannot move from '{old}' to '{new_status}'. Allowed: {allowed}")
    if new_status == "interview" and not db.scalar(select(Interview.interview_id).where(Interview.application_id == app.application_id).limit(1)):
        raise HTTPException(400, "Schedule an interview to move this application to the interview stage")
    if new_status == "selected":
        done = db.scalar(select(Interview.interview_id).where(
            and_(Interview.application_id == app.application_id, Interview.status == "completed")).limit(1))
        if not done:
            raise HTTPException(400, "Record interview feedback before selecting this candidate")
    app.status = new_status
    if not is_mysql(db):
        db.add(ApplicationStatusHistory(application_id=app.application_id, old_status=old, new_status=new_status,
                                        changed_by_user_id=user_id))
        _log(db, "applications", app.application_id, "UPDATE", {"status": old}, {"status": new_status}, user_id)
    db.commit()
    db.refresh(app)
    return app


def schedule_interview(db: Session, app: Application, interviewer: User, scheduled_at: datetime, duration: int,
                       mode: str, location: str | None, scheduled_by: int) -> Interview:
    if app.status not in ("shortlisted", "interview"):
        raise HTTPException(400, "Only shortlisted candidates can be interviewed")
    if scheduled_at < datetime.now() - timedelta(minutes=5):
        raise HTTPException(400, "Interview time must be in the future")
    window_end = scheduled_at + timedelta(minutes=duration)
    existing = db.scalars(select(Interview).where(
        Interview.interviewer_id == interviewer.user_id, Interview.status == "scheduled")).all()
    for other in existing:
        if scheduled_at < other.scheduled_at + timedelta(minutes=other.duration_minutes) and window_end > other.scheduled_at:
            raise HTTPException(409, "The interviewer already has an interview at that time")
    interview = Interview(application_id=app.application_id, interviewer_id=interviewer.user_id,
                          scheduled_at=scheduled_at, duration_minutes=duration, mode=mode, location_or_link=location)
    db.add(interview)
    db.flush()
    if not is_mysql(db):
        _log(db, "interviews", interview.interview_id, "INSERT",
             new={"application_id": app.application_id, "scheduled_at": scheduled_at.isoformat()}, user_id=scheduled_by)
        if app.status == "shortlisted":
            app.status = "interview"
            db.add(ApplicationStatusHistory(application_id=app.application_id, old_status="shortlisted",
                                            new_status="interview", changed_by_user_id=scheduled_by))
            _log(db, "applications", app.application_id, "UPDATE", {"status": "shortlisted"}, {"status": "interview"}, scheduled_by)
    db.commit()
    db.refresh(interview)
    db.refresh(app)
    return interview
