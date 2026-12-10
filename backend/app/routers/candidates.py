import re
import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.deps import current_candidate, require_roles
from app.models import (Candidate, CandidateSkill, Certification, Education, Experience, Job, Skill, User)
from app.routers.skills import get_or_create_skill
from app.schemas import (CandidateOut, CandidateSkillIn, CandidateUpdate, CertificationIn, EducationIn, ExperienceIn,
                         JobOut, ParsedResumeOut, ResumeConfirmIn)
from app.services import resume_parser
from app.services.matching import match_candidate_to_job
from app.services.serializers import candidate_out, job_out

router = APIRouter(prefix="/api/candidates", tags=["candidates"])


def _recalc_experience(db: Session, cand: Candidate):
    """Total experience = union-free sum of listed roles; leave the manual value alone if no roles exist."""
    db.refresh(cand)
    if cand.experience:
        days = sum(((e.end_date or date.today()) - e.start_date).days for e in cand.experience)
        cand.total_experience_years = round(min(days / 365.25, 60), 1)


@router.get("/me", response_model=CandidateOut)
def get_my_profile(cand: Candidate = Depends(current_candidate)):
    return candidate_out(cand)


@router.put("/me", response_model=CandidateOut)
def update_my_profile(body: CandidateUpdate, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(cand, k, v)
    db.commit()
    db.refresh(cand)
    return candidate_out(cand)


# ---- skills ----
@router.post("/me/skills", response_model=CandidateOut, status_code=201)
def add_skill(body: CandidateSkillIn, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    skill = get_or_create_skill(db, body.name)
    link = db.get(CandidateSkill, (cand.candidate_id, skill.skill_id))
    if link:
        link.proficiency, link.years_used = body.proficiency, body.years_used
    else:
        db.add(CandidateSkill(candidate_id=cand.candidate_id, skill_id=skill.skill_id,
                              proficiency=body.proficiency, years_used=body.years_used))
    db.commit()
    db.refresh(cand)
    return candidate_out(cand)


@router.delete("/me/skills/{skill_id}", response_model=CandidateOut)
def remove_skill(skill_id: int, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    link = db.get(CandidateSkill, (cand.candidate_id, skill_id))
    if not link:
        raise HTTPException(404, "Skill not on your profile")
    db.delete(link)
    db.commit()
    db.refresh(cand)
    return candidate_out(cand)


# ---- education / experience / certifications ----
def _add_child(db, cand, model, body):
    db.add(model(candidate_id=cand.candidate_id, **body.model_dump()))
    db.flush()


def _delete_child(db, cand, model, pk_name, item_id):
    row = db.get(model, item_id)
    if not row or row.candidate_id != cand.candidate_id:
        raise HTTPException(404, "Item not found")
    db.delete(row)
    db.flush()


@router.post("/me/education", response_model=CandidateOut, status_code=201)
def add_education(body: EducationIn, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    _add_child(db, cand, Education, body)
    db.commit(); db.refresh(cand)
    return candidate_out(cand)


@router.delete("/me/education/{item_id}", response_model=CandidateOut)
def delete_education(item_id: int, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    _delete_child(db, cand, Education, "education_id", item_id)
    db.commit(); db.refresh(cand)
    return candidate_out(cand)


@router.post("/me/experience", response_model=CandidateOut, status_code=201)
def add_experience(body: ExperienceIn, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    _add_child(db, cand, Experience, body)
    _recalc_experience(db, cand)
    db.commit(); db.refresh(cand)
    return candidate_out(cand)


@router.delete("/me/experience/{item_id}", response_model=CandidateOut)
def delete_experience(item_id: int, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    _delete_child(db, cand, Experience, "experience_id", item_id)
    _recalc_experience(db, cand)
    db.commit(); db.refresh(cand)
    return candidate_out(cand)


@router.post("/me/certifications", response_model=CandidateOut, status_code=201)
def add_certification(body: CertificationIn, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    _add_child(db, cand, Certification, body)
    db.commit(); db.refresh(cand)
    return candidate_out(cand)


@router.delete("/me/certifications/{item_id}", response_model=CandidateOut)
def delete_certification(item_id: int, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    _delete_child(db, cand, Certification, "certification_id", item_id)
    db.commit(); db.refresh(cand)
    return candidate_out(cand)


# ---- resume ----
@router.post("/me/resume", response_model=ParsedResumeOut)
async def upload_resume(file: UploadFile = File(...), cand: Candidate = Depends(current_candidate),
                        db: Session = Depends(get_db)):
    """Store the PDF and return what was extracted. Nothing is added to the profile until the candidate confirms."""
    data = await file.read()
    if len(data) > settings.MAX_RESUME_MB * 1024 * 1024:
        raise HTTPException(413, f"Resume must be smaller than {settings.MAX_RESUME_MB} MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(415, "Please upload a PDF file")
    known = [s for s in db.scalars(select(Skill.name)).all()]
    try:
        text, parsed = resume_parser.parse_resume_pdf(data, known)
    except Exception:
        raise HTTPException(422, "We could not read this PDF. Try exporting it again or upload a text-based PDF")
    if not text:
        raise HTTPException(422, "No text found in this PDF (scanned image?). Upload a text-based PDF")
    folder = Path(settings.UPLOAD_DIR); folder.mkdir(parents=True, exist_ok=True)
    name = f"resume_{cand.candidate_id}_{uuid.uuid4().hex[:8]}.pdf"
    (folder / name).write_bytes(data)
    if cand.resume_path:
        Path(cand.resume_path).unlink(missing_ok=True)
    cand.resume_path, cand.resume_text = str(folder / name), text
    db.commit()
    return ParsedResumeOut(**parsed)


@router.post("/me/resume/confirm", response_model=CandidateOut)
def confirm_resume(body: ResumeConfirmIn, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    have = {cs.skill_id for cs in cand.skills}
    for name in body.skills:
        skill = get_or_create_skill(db, name)
        if skill.skill_id not in have:
            db.add(CandidateSkill(candidate_id=cand.candidate_id, skill_id=skill.skill_id, proficiency=3))
            have.add(skill.skill_id)
    existing_edu = {(e.degree_level, (e.field_of_study or "").lower()) for e in cand.education}
    for e in body.education:
        if (e.degree_level, (e.field_of_study or "").lower()) not in existing_edu:
            db.add(Education(candidate_id=cand.candidate_id, **e.model_dump()))
    existing_certs = {c.name.lower() for c in cand.certifications}
    for name in body.certifications:
        if name.lower() not in existing_certs:
            db.add(Certification(candidate_id=cand.candidate_id, name=name[:150]))
    if body.experience_years is not None and not cand.experience:
        cand.total_experience_years = body.experience_years
    if body.phone and not cand.phone:
        cand.phone = body.phone
    db.commit()
    db.refresh(cand)
    return candidate_out(cand)


@router.get("/me/resume/download")
def download_my_resume(cand: Candidate = Depends(current_candidate)):
    if not cand.resume_path or not Path(cand.resume_path).exists():
        raise HTTPException(404, "No resume uploaded")
    return FileResponse(cand.resume_path, media_type="application/pdf", filename="resume.pdf")


# ---- recommendations ----
@router.get("/me/recommendations", response_model=list[JobOut])
def recommended_jobs(limit: int = 10, cand: Candidate = Depends(current_candidate), db: Session = Depends(get_db)):
    from app.models import Application
    applied = set(db.scalars(select(Application.job_id).where(Application.candidate_id == cand.candidate_id)).all())
    jobs = db.scalars(select(Job).where(Job.status == "open")).all()
    scored = []
    for j in jobs:
        if j.job_id in applied or (j.deadline and j.deadline < date.today()):
            continue
        m = match_candidate_to_job(cand, j)
        scored.append((m["total"], j, m))
    scored.sort(key=lambda t: -t[0])
    return [job_out(j, match={"total": s, "breakdown": m["breakdown"], "summary": m["summary"]}, has_applied=False)
            for s, j, m in scored[:limit]]


# ---- recruiter / admin view of a candidate ----
@router.get("/{candidate_id}", response_model=CandidateOut)
def view_candidate(candidate_id: int, _: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    cand = db.get(Candidate, candidate_id)
    if not cand:
        raise HTTPException(404, "Candidate not found")
    return candidate_out(cand)


@router.get("/{candidate_id}/resume")
def view_candidate_resume(candidate_id: int, _: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    cand = db.get(Candidate, candidate_id)
    if not cand or not cand.resume_path or not Path(cand.resume_path).exists():
        raise HTTPException(404, "No resume available")
    return FileResponse(cand.resume_path, media_type="application/pdf", filename=f"resume_{candidate_id}.pdf")
