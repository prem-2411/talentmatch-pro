from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

DegreeLevel = Literal["high_school", "diploma", "bachelor", "master", "doctorate"]
AppStatus = Literal["applied", "shortlisted", "interview", "selected", "rejected"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth / users ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=2, max_length=150)
    role: Literal["candidate", "recruiter"] = "candidate"
    company_name: str | None = Field(default=None, max_length=150)   # required for recruiters
    job_title: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(ORM):
    user_id: int
    email: str
    full_name: str
    role_name: str
    is_active: bool
    created_at: datetime | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AdminCreateUserIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str
    role: Literal["admin", "recruiter", "candidate"]
    company_name: str | None = None


class AdminUpdateUserIn(BaseModel):
    is_active: bool | None = None
    role: Literal["admin", "recruiter", "candidate"] | None = None


# ---------- skills ----------
class SkillOut(ORM):
    skill_id: int
    name: str
    category: str | None = None


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: str | None = None


# ---------- candidate profile ----------
class CandidateSkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    proficiency: int = Field(default=3, ge=1, le=5)
    years_used: float | None = Field(default=None, ge=0, le=60)


class CandidateSkillOut(BaseModel):
    skill_id: int
    name: str
    category: str | None = None
    proficiency: int
    years_used: float | None = None


class EducationIn(BaseModel):
    degree_level: DegreeLevel
    field_of_study: str | None = None
    institution: str | None = None
    end_year: int | None = Field(default=None, ge=1950, le=2100)


class EducationOut(EducationIn, ORM):
    education_id: int


class ExperienceIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    company: str = Field(min_length=1, max_length=150)
    start_date: date
    end_date: date | None = None
    description: str | None = None

    @field_validator("end_date")
    @classmethod
    def _end_after_start(cls, v, info):
        if v and info.data.get("start_date") and v < info.data["start_date"]:
            raise ValueError("end_date must be on or after start_date")
        return v


class ExperienceOut(ExperienceIn, ORM):
    experience_id: int


class CertificationIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    issuer: str | None = None
    year_obtained: int | None = Field(default=None, ge=1950, le=2100)


class CertificationOut(CertificationIn, ORM):
    certification_id: int


class CandidateUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=30)
    headline: str | None = Field(default=None, max_length=200)
    summary: str | None = None
    location: str | None = Field(default=None, max_length=120)
    open_to_relocation: bool | None = None
    total_experience_years: float | None = Field(default=None, ge=0, le=60)


class CandidateOut(BaseModel):
    candidate_id: int
    user_id: int
    full_name: str
    email: str
    phone: str | None
    headline: str | None
    summary: str | None
    location: str | None
    open_to_relocation: bool
    total_experience_years: float
    has_resume: bool
    skills: list[CandidateSkillOut]
    education: list[EducationOut]
    experience: list[ExperienceOut]
    certifications: list[CertificationOut]


class ParsedResumeOut(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = []
    education: list[dict] = []
    experience_years: float = 0
    certifications: list[str] = []


class ResumeConfirmIn(BaseModel):
    """What the candidate agreed to import after reviewing the parsed resume."""
    skills: list[str] = []
    education: list[EducationIn] = []
    certifications: list[str] = []
    experience_years: float | None = Field(default=None, ge=0, le=60)
    phone: str | None = None


# ---------- jobs ----------
class JobSkillIn(BaseModel):
    name: str
    importance: Literal["required", "preferred"] = "required"


class JobIn(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10)
    location: str | None = None
    is_remote: bool = False
    employment_type: Literal["full_time", "part_time", "contract", "internship"] = "full_time"
    min_experience: float = Field(default=0, ge=0, le=60)
    max_experience: float | None = Field(default=None, ge=0, le=60)
    required_education: DegreeLevel | None = None
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    status: Literal["draft", "open", "closed"] = "open"
    deadline: date | None = None
    skills: list[JobSkillIn] = []
    certifications: list[str] = []

    @field_validator("max_experience")
    @classmethod
    def _max_exp(cls, v, info):
        if v is not None and v < info.data.get("min_experience", 0):
            raise ValueError("max_experience must be >= min_experience")
        return v

    @field_validator("salary_max")
    @classmethod
    def _max_salary(cls, v, info):
        lo = info.data.get("salary_min")
        if v is not None and lo is not None and v < lo:
            raise ValueError("salary_max must be >= salary_min")
        return v


class JobOut(BaseModel):
    job_id: int
    title: str
    description: str
    company: str
    recruiter_id: int
    location: str | None
    is_remote: bool
    employment_type: str
    min_experience: float
    max_experience: float | None
    required_education: str | None
    salary_min: int | None
    salary_max: int | None
    status: str
    posted_at: datetime | None
    deadline: date | None
    skills: list[JobSkillIn]
    certifications: list[str]
    applicant_count: int | None = None
    match: dict | None = None            # filled for candidates: their own score for this job
    has_applied: bool | None = None


class JobListOut(BaseModel):
    items: list[JobOut]
    total: int
    page: int
    page_size: int


# ---------- applications ----------
class ApplyIn(BaseModel):
    job_id: int
    cover_letter: str | None = Field(default=None, max_length=5000)


class StatusChangeIn(BaseModel):
    status: AppStatus


class HistoryOut(ORM):
    history_id: int
    old_status: str | None
    new_status: str
    changed_by_user_id: int | None
    changed_at: datetime


class ApplicationOut(BaseModel):
    application_id: int
    job_id: int
    job_title: str
    company: str
    candidate_id: int
    candidate_name: str
    candidate_email: str
    status: str
    match_score: float | None
    score_breakdown: dict | None
    cover_letter: str | None
    applied_at: datetime | None
    updated_at: datetime | None
    interviews: list[dict] = []


class RankedCandidateOut(BaseModel):
    candidate_id: int
    full_name: str
    email: str
    headline: str | None
    location: str | None
    total_experience_years: float
    score: float
    breakdown: dict
    summary: str
    application_id: int | None = None
    application_status: str | None = None


# ---------- interviews ----------
class InterviewIn(BaseModel):
    application_id: int
    scheduled_at: datetime
    duration_minutes: int = Field(default=45, ge=10, le=480)
    mode: Literal["online", "onsite", "phone"] = "online"
    location_or_link: str | None = Field(default=None, max_length=300)
    interviewer_id: int | None = None          # defaults to the scheduling recruiter


class InterviewUpdate(BaseModel):
    scheduled_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=10, le=480)
    mode: Literal["online", "onsite", "phone"] | None = None
    location_or_link: str | None = None
    status: Literal["scheduled", "cancelled"] | None = None


class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    recommendation: Literal["strong_hire", "hire", "no_hire", "strong_no_hire"]
    comments: str | None = None


class InterviewOut(BaseModel):
    interview_id: int
    application_id: int
    job_title: str
    candidate_name: str
    interviewer_id: int
    interviewer_name: str
    scheduled_at: datetime
    duration_minutes: int
    mode: str
    location_or_link: str | None
    status: str
    feedback: dict | None = None
