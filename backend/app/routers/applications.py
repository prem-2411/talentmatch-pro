from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import current_candidate, get_current_user, require_roles
from app.models import Application, ApplicationStatusHistory, Candidate, Interview, Job, User
from app.schemas import ApplicationOut, ApplyIn, HistoryOut, StatusChangeIn
from app.services import workflow
from app.services.serializers import application_out

router = APIRouter(prefix="/api", tags=["applications"])


def _interviews_for(db: Session, app_ids: list[int]) -> dict[int, list[Interview]]:
    out: dict[int, list[Interview]] = {}
    if not app_ids:
        return out
    for i in db.scalars(select(Interview).where(Interview.application_id.in_(app_ids)).order_by(Interview.scheduled_at)).all():
        out.setdefault(i.application_id, []).append(i)
    return out


def _can_view(db: Session, app: Application, user: User) -> None:
    if user.role_name == "admin":
        return
    if user.role_name == "candidate" and app.candidate.user_id == user.user_id:
        return
    if user.role_name == "recruiter" and app.job.recruiter.user_id == user.user_id:
        return
    raise HTTPException(403, "You do not have access to this application")


@router.post("/applications", response_model=ApplicationOut, status_code=201)
def apply(body: ApplyIn, user: User = Depends(require_roles("candidate")), cand: Candidate = Depends(current_candidate),
          db: Session = Depends(get_db)):
    job = db.get(Job, body.job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    app = workflow.apply_to_job(db, cand, job, body.cover_letter, user.user_id)
    return application_out(app)


@router.get("/applications/mine", response_model=list[ApplicationOut])
def my_applications(cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    apps = db.scalars(select(Application).where(Application.candidate_id == cand.candidate_id)
                      .order_by(Application.applied_at.desc(), Application.application_id.desc())).all()
    ivs = _interviews_for(db, [a.application_id for a in apps])
    return [application_out(a, ivs.get(a.application_id, []), hide_feedback=True) for a in apps]


@router.delete("/applications/{application_id}", status_code=204)
def withdraw(application_id: int, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    app = db.get(Application, application_id)
    if not app or app.candidate_id != cand.candidate_id:
        raise HTTPException(404, "Application not found")
    if app.status != "applied":
        raise HTTPException(400, "You can only withdraw an application that has not been shortlisted yet")
    db.delete(app)
    db.commit()


@router.get("/jobs/{job_id}/applications", response_model=list[ApplicationOut])
def job_applications(job_id: int, status: str | None = None, user: User = Depends(require_roles("recruiter", "admin")),
                     db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if user.role_name == "recruiter" and job.recruiter.user_id != user.user_id:
        raise HTTPException(403, "You can only view applicants for your own jobs")
    stmt = select(Application).where(Application.job_id == job_id)
    if status:
        stmt = stmt.where(Application.status == status)
    apps = db.scalars(stmt.order_by(Application.match_score.desc(), Application.application_id)).all()
    ivs = _interviews_for(db, [a.application_id for a in apps])
    return [application_out(a, ivs.get(a.application_id, [])) for a in apps]


@router.get("/applications/{application_id}", response_model=ApplicationOut)
def get_application(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = db.get(Application, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    _can_view(db, app, user)
    ivs = _interviews_for(db, [application_id]).get(application_id, [])
    return application_out(app, ivs, hide_feedback=user.role_name == "candidate")


@router.patch("/applications/{application_id}/status", response_model=ApplicationOut)
def update_status(application_id: int, body: StatusChangeIn, user: User = Depends(require_roles("recruiter", "admin")),
                  db: Session = Depends(get_db)):
    app = db.get(Application, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    _can_view(db, app, user)
    app = workflow.change_status(db, app, body.status, user.user_id)
    return application_out(app, _interviews_for(db, [application_id]).get(application_id, []))


@router.get("/applications/{application_id}/history", response_model=list[HistoryOut])
def history(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = db.get(Application, application_id)
    if not app:
        raise HTTPException(404, "Application not found")
    _can_view(db, app, user)
    return db.scalars(select(ApplicationStatusHistory).where(ApplicationStatusHistory.application_id == application_id)
                      .order_by(ApplicationStatusHistory.history_id)).all()
