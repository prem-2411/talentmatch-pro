from app.models import Application, Candidate, Interview, Job
from app.schemas import (ApplicationOut, CandidateOut, CandidateSkillOut, InterviewOut, JobOut, JobSkillIn)


def candidate_out(c: Candidate) -> CandidateOut:
    return CandidateOut(
        candidate_id=c.candidate_id, user_id=c.user_id, full_name=c.user.full_name, email=c.user.email,
        phone=c.phone, headline=c.headline, summary=c.summary, location=c.location,
        open_to_relocation=bool(c.open_to_relocation), total_experience_years=float(c.total_experience_years or 0),
        has_resume=bool(c.resume_path),
        skills=[CandidateSkillOut(skill_id=s.skill_id, name=s.skill.name, category=s.skill.category,
                                  proficiency=s.proficiency, years_used=float(s.years_used) if s.years_used is not None else None)
                for s in sorted(c.skills, key=lambda x: (-x.proficiency, x.skill.name))],
        education=c.education, experience=c.experience, certifications=c.certifications)


def job_out(j: Job, applicant_count: int | None = None, match: dict | None = None, has_applied: bool | None = None) -> JobOut:
    return JobOut(
        job_id=j.job_id, title=j.title, description=j.description, company=j.company.name, recruiter_id=j.recruiter_id,
        location=j.location, is_remote=bool(j.is_remote), employment_type=j.employment_type,
        min_experience=float(j.min_experience or 0),
        max_experience=float(j.max_experience) if j.max_experience is not None else None,
        required_education=j.required_education, salary_min=j.salary_min, salary_max=j.salary_max, status=j.status,
        posted_at=j.posted_at, deadline=j.deadline,
        skills=[JobSkillIn(name=s.skill.name, importance=s.importance) for s in j.skills],
        certifications=[c.name for c in j.certifications],
        applicant_count=applicant_count, match=match, has_applied=has_applied)


def interview_out(i: Interview) -> InterviewOut:
    fb = None
    if i.feedback:
        fb = {"rating": i.feedback.rating, "recommendation": i.feedback.recommendation,
              "comments": i.feedback.comments, "submitted_at": i.feedback.submitted_at.isoformat() if i.feedback.submitted_at else None}
    return InterviewOut(
        interview_id=i.interview_id, application_id=i.application_id, job_title=i.application.job.title,
        candidate_name=i.application.candidate.user.full_name, interviewer_id=i.interviewer_id,
        interviewer_name=i.interviewer.full_name, scheduled_at=i.scheduled_at, duration_minutes=i.duration_minutes,
        mode=i.mode, location_or_link=i.location_or_link, status=i.status, feedback=fb)


def application_out(a: Application, interviews: list[Interview] | None = None, hide_feedback: bool = False) -> ApplicationOut:
    ivs = []
    for i in interviews or []:
        d = interview_out(i).model_dump(mode="json")
        if hide_feedback:
            d["feedback"] = None
        ivs.append(d)
    return ApplicationOut(
        application_id=a.application_id, job_id=a.job_id, job_title=a.job.title, company=a.job.company.name,
        candidate_id=a.candidate_id, candidate_name=a.candidate.user.full_name, candidate_email=a.candidate.user.email,
        status=a.status, match_score=float(a.match_score) if a.match_score is not None else None,
        score_breakdown=a.score_breakdown, cover_letter=a.cover_letter, applied_at=a.applied_at,
        updated_at=a.updated_at, interviews=ivs)
