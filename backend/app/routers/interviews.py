from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db, is_mysql
from app.deps import get_current_user, require_roles
from app.models import Application, Candidate, Interview, InterviewFeedback, Job, Recruiter, User
from app.schemas import FeedbackIn, InterviewIn, InterviewOut, InterviewUpdate
from app.services import workflow
from app.services.serializers import interview_out

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


def _manage_check(i: Interview, user: User):
    if user.role_name == "admin":
        return
    if user.role_name == "recruiter" and (i.application.job.recruiter.user_id == user.user_id or i.interviewer_id == user.user_id):
        return
    raise HTTPException(403, "You cannot manage this interview")


@router.post("", response_model=InterviewOut, status_code=201)
def schedule(body: InterviewIn, user: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    app = db.get(Application, body.application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    if user.role_name == "recruiter" and app.job.recruiter.user_id != user.user_id:
        raise HTTPException(403, "You can only schedule interviews for your own jobs")
    interviewer = user
    if body.interviewer_id and body.interviewer_id != user.user_id:
        interviewer = db.get(User, body.interviewer_id)
        if not interviewer or interviewer.role_name not in ("recruiter", "admin") or not interviewer.is_active:
            raise HTTPException(400, "Interviewer must be an active recruiter or admin")
    scheduled_at = body.scheduled_at.replace(tzinfo=None) if body.scheduled_at.tzinfo else body.scheduled_at
    i = workflow.schedule_interview(db, app, interviewer, scheduled_at, body.duration_minutes, body.mode,
                                    body.location_or_link, user.user_id)
    return interview_out(i)


@router.get("", response_model=list[InterviewOut])
def list_interviews(status: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Interview).join(Application, Application.application_id == Interview.application_id)
    if user.role_name == "candidate":
        cand = db.scalar(select(Candidate).where(Candidate.user_id == user.user_id))
        stmt = stmt.where(Application.candidate_id == cand.candidate_id)
    elif user.role_name == "recruiter":
        rec = db.scalar(select(Recruiter).where(Recruiter.user_id == user.user_id))
        stmt = stmt.join(Job, Job.job_id == Application.job_id).where(Job.recruiter_id == rec.recruiter_id)
    if status:
        stmt = stmt.where(Interview.status == status)
    rows = db.scalars(stmt.order_by(Interview.scheduled_at.desc())).unique().all()
    out = [interview_out(i) for i in rows]
    if user.role_name == "candidate":
        for o in out:
            o.feedback = None                     # candidates never see internal evaluations
    return out


@router.patch("/{interview_id}", response_model=InterviewOut)
def update_interview(interview_id: int, body: InterviewUpdate, user: User = Depends(require_roles("recruiter", "admin")),
                     db: Session = Depends(get_db)):
    from datetime import timedelta
    i = db.get(Interview, interview_id)
    if not i:
        raise HTTPException(404, "Interview not found")
    _manage_check(i, user)
    if i.status == "completed":
        raise HTTPException(400, "A completed interview cannot be changed")
    data = body.model_dump(exclude_unset=True)
    if "scheduled_at" in data and data["scheduled_at"] is not None and data["scheduled_at"].tzinfo:
        data["scheduled_at"] = data["scheduled_at"].replace(tzinfo=None)
    start = data.get("scheduled_at", i.scheduled_at)
    dur = data.get("duration_minutes", i.duration_minutes)
    if ("scheduled_at" in data or "duration_minutes" in data) and data.get("status") != "cancelled":
        others = db.scalars(select(Interview).where(Interview.interviewer_id == i.interviewer_id,
                                                    Interview.status == "scheduled",
                                                    Interview.interview_id != i.interview_id)).unique().all()
        for o in others:
            if start < o.scheduled_at + timedelta(minutes=o.duration_minutes) and start + timedelta(minutes=dur) > o.scheduled_at:
                raise HTTPException(409, "The interviewer already has an interview at that time")
    for k, v in data.items():
        setattr(i, k, v)
    db.commit()
    db.refresh(i)
    return interview_out(i)


@router.post("/{interview_id}/feedback", response_model=InterviewOut, status_code=201)
def submit_feedback(interview_id: int, body: FeedbackIn, user: User = Depends(require_roles("recruiter", "admin")),
                    db: Session = Depends(get_db)):
    i = db.get(Interview, interview_id)
    if not i:
        raise HTTPException(404, "Interview not found")
    _manage_check(i, user)
    if i.status == "cancelled":
        raise HTTPException(400, "This interview was cancelled")
    db.add(InterviewFeedback(interview_id=interview_id, rating=body.rating, recommendation=body.recommendation,
                             comments=body.comments, submitted_by=user.user_id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Feedback has already been submitted for this interview")
    if not is_mysql(db):                           # on MySQL the trigger marks the interview completed
        i.status = "completed"
    db.commit()
    db.refresh(i)
    return interview_out(i)
