from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import current_recruiter, get_current_user, require_roles
from app.models import (Application, Candidate, Job, JobCertification, JobSkill, Recruiter, Skill, User)
from app.routers.skills import get_or_create_skill
from app.schemas import JobIn, JobListOut, JobOut, RankedCandidateOut
from app.services.matching import compute_match, profile_from_candidate, requirements_from_job
from app.services.serializers import job_out

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _apply_body(db: Session, job: Job, body: JobIn):
    data = body.model_dump(exclude={"skills", "certifications"})
    for k, v in data.items():
        setattr(job, k, v)
    job.skills.clear()
    job.certifications.clear()
    db.flush()
    seen = set()
    for s in body.skills:
        skill = get_or_create_skill(db, s.name)
        if skill.skill_id in seen:
            continue
        seen.add(skill.skill_id)
        job.skills.append(JobSkill(skill_id=skill.skill_id, importance=s.importance))
    for name in dict.fromkeys(c.strip() for c in body.certifications if c.strip()):
        job.certifications.append(JobCertification(name=name))


def _owned_job(db: Session, job_id: int, user: User) -> Job:
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if user.role_name == "recruiter" and job.recruiter.user_id != user.user_id:
        raise HTTPException(403, "You can only manage your own jobs")
    return job


@router.get("", response_model=JobListOut)
def search_jobs(q: str | None = None, location: str | None = None, remote: bool | None = None,
                employment_type: str | None = None, max_experience: float | None = Query(None, ge=0),
                skill: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Candidates see open jobs (with their personal match score); recruiters/admins see all matching jobs."""
    stmt = select(Job)
    if user.role_name == "candidate":
        stmt = stmt.where(Job.status == "open", or_(Job.deadline.is_(None), Job.deadline >= date.today()))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Job.title.like(like), Job.description.like(like)))
    if location:
        stmt = stmt.where(Job.location.like(f"%{location}%"))
    if remote is not None:
        stmt = stmt.where(Job.is_remote == remote)
    if employment_type:
        stmt = stmt.where(Job.employment_type == employment_type)
    if max_experience is not None:
        stmt = stmt.where(Job.min_experience <= max_experience)
    if skill:
        stmt = stmt.where(Job.job_id.in_(select(JobSkill.job_id).join(Skill).where(Skill.name.like(f"%{skill}%"))))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    jobs = db.scalars(stmt.order_by(Job.posted_at.desc(), Job.job_id.desc()).offset((page - 1) * page_size).limit(page_size)).all()

    cand = applied = None
    if user.role_name == "candidate":
        cand = db.scalar(select(Candidate).where(Candidate.user_id == user.user_id))
        applied = set(db.scalars(select(Application.job_id).where(Application.candidate_id == cand.candidate_id)).all())
    items = []
    for j in jobs:
        match = None
        if cand:
            r = compute_match(profile_from_candidate(cand), requirements_from_job(j))
            match = {"total": r["total"], "breakdown": r["breakdown"], "summary": r["summary"]}
        items.append(job_out(j, match=match, has_applied=(j.job_id in applied) if applied is not None else None))
    return JobListOut(items=items, total=total, page=page, page_size=page_size)


@router.get("/mine", response_model=list[JobOut])
def my_jobs(rec: Recruiter = Depends(current_recruiter), db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).where(Job.recruiter_id == rec.recruiter_id).order_by(Job.posted_at.desc(), Job.job_id.desc())).all()
    counts = dict(db.execute(select(Application.job_id, func.count()).group_by(Application.job_id)).all())
    return [job_out(j, applicant_count=counts.get(j.job_id, 0)) for j in jobs]


@router.post("", response_model=JobOut, status_code=201)
def create_job(body: JobIn, rec: Recruiter = Depends(current_recruiter), db: Session = Depends(get_db)):
    job = Job(recruiter_id=rec.recruiter_id, company_id=rec.company_id, title=body.title, description=body.description)
    db.add(job)
    db.flush()
    _apply_body(db, job, body)
    db.commit()
    db.refresh(job)
    return job_out(job, applicant_count=0)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job or (user.role_name == "candidate" and job.status != "open"):
        raise HTTPException(404, "Job not found")
    match = applied = None
    if user.role_name == "candidate":
        cand = db.scalar(select(Candidate).where(Candidate.user_id == user.user_id))
        r = compute_match(profile_from_candidate(cand), requirements_from_job(job))
        match = {"total": r["total"], "breakdown": r["breakdown"], "summary": r["summary"]}
        applied = db.scalar(select(Application.application_id).where(
            Application.job_id == job_id, Application.candidate_id == cand.candidate_id)) is not None
    count = db.scalar(select(func.count()).select_from(Application).where(Application.job_id == job_id)) \
        if user.role_name != "candidate" else None
    return job_out(job, applicant_count=count, match=match, has_applied=applied)


@router.put("/{job_id}", response_model=JobOut)
def update_job(job_id: int, body: JobIn, user: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    job = _owned_job(db, job_id, user)
    _apply_body(db, job, body)
    db.commit()
    db.refresh(job)
    return job_out(job)


@router.delete("/{job_id}", status_code=204)
def close_or_delete_job(job_id: int, hard: bool = False, user: User = Depends(require_roles("recruiter", "admin")),
                        db: Session = Depends(get_db)):
    """Default: close the job (keeps applications). hard=true deletes it, only allowed when it has no applications."""
    job = _owned_job(db, job_id, user)
    if hard:
        if db.scalar(select(func.count()).select_from(Application).where(Application.job_id == job_id)):
            raise HTTPException(409, "This job has applications. Close it instead of deleting it")
        db.delete(job)
    else:
        job.status = "closed"
    db.commit()


@router.get("/{job_id}/ranked-candidates", response_model=list[RankedCandidateOut])
def rank_candidates(job_id: int, scope: str = Query("applicants", pattern="^(applicants|all)$"), limit: int = Query(25, le=100),
                    min_score: float = Query(0, ge=0, le=100), user: User = Depends(require_roles("recruiter", "admin")),
                    db: Session = Depends(get_db)):
    """Rank applicants (default) or the whole talent pool against a job, with explainable score breakdowns."""
    job = _owned_job(db, job_id, user)
    req = requirements_from_job(job)
    apps = {a.candidate_id: a for a in db.scalars(select(Application).where(Application.job_id == job_id)).all()}
    if scope == "applicants":
        cands = [a.candidate for a in apps.values()]
    else:
        cands = db.scalars(select(Candidate)).all()
    ranked = []
    for c in cands:
        r = compute_match(profile_from_candidate(c), req)
        if r["total"] < min_score:
            continue
        a = apps.get(c.candidate_id)
        ranked.append(RankedCandidateOut(
            candidate_id=c.candidate_id, full_name=c.user.full_name, email=c.user.email, headline=c.headline,
            location=c.location, total_experience_years=float(c.total_experience_years or 0), score=r["total"],
            breakdown=r["breakdown"], summary=r["summary"], application_id=a.application_id if a else None,
            application_status=a.status if a else None))
    ranked.sort(key=lambda x: -x.score)
    return ranked[:limit]
