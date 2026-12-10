"""SQLAlchemy models. They mirror database/01_schema.sql (the source of truth for MySQL)."""
from datetime import date, datetime

from sqlalchemy import (JSON, BigInteger, Boolean, CheckConstraint, Date, DateTime, Enum, ForeignKey, Integer,
                        Numeric, SmallInteger, String, Text, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

DEGREE_LEVELS = ("high_school", "diploma", "bachelor", "master", "doctorate")
EMPLOYMENT_TYPES = ("full_time", "part_time", "contract", "internship")
JOB_STATUSES = ("draft", "open", "closed")
APP_STATUSES = ("applied", "shortlisted", "interview", "selected", "rejected")
INTERVIEW_MODES = ("online", "onsite", "phone")
INTERVIEW_STATUSES = ("scheduled", "completed", "cancelled")
RECOMMENDATIONS = ("strong_hire", "hire", "no_hire", "strong_no_hire")


class Role(Base):
    __tablename__ = "roles"
    role_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)


class User(Base):
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(150))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.role_id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    role: Mapped[Role] = relationship(lazy="joined")
    candidate: Mapped["Candidate | None"] = relationship(back_populates="user", uselist=False)
    recruiter: Mapped["Recruiter | None"] = relationship(back_populates="user", uselist=False)

    @property
    def role_name(self) -> str:
        return self.role.name


class Company(Base):
    __tablename__ = "companies"
    company_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    industry: Mapped[str | None] = mapped_column(String(100))
    website: Mapped[str | None] = mapped_column(String(255))


class Recruiter(Base):
    __tablename__ = "recruiters"
    recruiter_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.company_id"))
    job_title: Mapped[str | None] = mapped_column(String(100))

    user: Mapped[User] = relationship(back_populates="recruiter")
    company: Mapped[Company] = relationship(lazy="joined")


class Skill(Base):
    __tablename__ = "skills"
    skill_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    category: Mapped[str | None] = mapped_column(String(50))


class Candidate(Base):
    __tablename__ = "candidates"
    candidate_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30))
    headline: Mapped[str | None] = mapped_column(String(200))
    summary: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(120))
    open_to_relocation: Mapped[bool] = mapped_column(Boolean, default=False)
    total_experience_years: Mapped[float] = mapped_column(Numeric(4, 1), default=0)
    resume_path: Mapped[str | None] = mapped_column(String(500))
    resume_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    user: Mapped[User] = relationship(back_populates="candidate", lazy="joined")
    skills: Mapped[list["CandidateSkill"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    education: Mapped[list["Education"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    experience: Mapped[list["Experience"]] = relationship(cascade="all, delete-orphan", lazy="selectin",
                                                          order_by="Experience.start_date.desc()")
    certifications: Mapped[list["Certification"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.candidate_id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.skill_id", ondelete="CASCADE"), primary_key=True)
    proficiency: Mapped[int] = mapped_column(SmallInteger, default=3)
    years_used: Mapped[float | None] = mapped_column(Numeric(3, 1))
    skill: Mapped[Skill] = relationship(lazy="joined")
    __table_args__ = (CheckConstraint("proficiency BETWEEN 1 AND 5", name="chk_cs_prof"),)


class Education(Base):
    __tablename__ = "education"
    education_id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.candidate_id", ondelete="CASCADE"))
    degree_level: Mapped[str] = mapped_column(Enum(*DEGREE_LEVELS, name="degree_level"))
    field_of_study: Mapped[str | None] = mapped_column(String(120))
    institution: Mapped[str | None] = mapped_column(String(150))
    end_year: Mapped[int | None] = mapped_column(SmallInteger)


class Experience(Base):
    __tablename__ = "experience"
    experience_id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.candidate_id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(120))
    company: Mapped[str] = mapped_column(String(150))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)


class Certification(Base):
    __tablename__ = "certifications"
    certification_id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.candidate_id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150))
    issuer: Mapped[str | None] = mapped_column(String(150))
    year_obtained: Mapped[int | None] = mapped_column(SmallInteger)


class Job(Base):
    __tablename__ = "jobs"
    job_id: Mapped[int] = mapped_column(primary_key=True)
    recruiter_id: Mapped[int] = mapped_column(ForeignKey("recruiters.recruiter_id"))
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.company_id"))
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(120))
    is_remote: Mapped[bool] = mapped_column(Boolean, default=False)
    employment_type: Mapped[str] = mapped_column(Enum(*EMPLOYMENT_TYPES, name="employment_type"), default="full_time")
    min_experience: Mapped[float] = mapped_column(Numeric(4, 1), default=0)
    max_experience: Mapped[float | None] = mapped_column(Numeric(4, 1))
    required_education: Mapped[str | None] = mapped_column(Enum(*DEGREE_LEVELS, name="req_education"))
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Enum(*JOB_STATUSES, name="job_status"), default="open")
    posted_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    deadline: Mapped[date | None] = mapped_column(Date)

    recruiter: Mapped[Recruiter] = relationship(lazy="joined")
    company: Mapped[Company] = relationship(lazy="joined")
    skills: Mapped[list["JobSkill"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    certifications: Mapped[list["JobCertification"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class JobSkill(Base):
    __tablename__ = "job_skills"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.job_id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.skill_id", ondelete="CASCADE"), primary_key=True)
    importance: Mapped[str] = mapped_column(Enum("required", "preferred", name="importance"), default="required")
    skill: Mapped[Skill] = relationship(lazy="joined")


class JobCertification(Base):
    __tablename__ = "job_certifications"
    job_certification_id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.job_id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(150))


class Application(Base):
    __tablename__ = "applications"
    application_id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.job_id", ondelete="CASCADE"))
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.candidate_id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(Enum(*APP_STATUSES, name="app_status"), default="applied")
    match_score: Mapped[float | None] = mapped_column(Numeric(5, 2))
    score_breakdown: Mapped[dict | None] = mapped_column(JSON)
    cover_letter: Mapped[str | None] = mapped_column(Text)
    applied_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    job: Mapped[Job] = relationship(lazy="joined")
    candidate: Mapped[Candidate] = relationship(lazy="joined")
    __table_args__ = (UniqueConstraint("job_id", "candidate_id", name="uq_app_job_candidate"),)


class ApplicationStatusHistory(Base):
    __tablename__ = "application_status_history"
    history_id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.application_id", ondelete="CASCADE"))
    old_status: Mapped[str | None] = mapped_column(String(20))
    new_status: Mapped[str] = mapped_column(String(20))
    changed_by_user_id: Mapped[int | None] = mapped_column(Integer)
    changed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Interview(Base):
    __tablename__ = "interviews"
    interview_id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.application_id", ondelete="CASCADE"))
    interviewer_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime)
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, default=45)
    mode: Mapped[str] = mapped_column(Enum(*INTERVIEW_MODES, name="interview_mode"), default="online")
    location_or_link: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(Enum(*INTERVIEW_STATUSES, name="interview_status"), default="scheduled")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    application: Mapped[Application] = relationship(lazy="joined")
    interviewer: Mapped[User] = relationship(lazy="joined")
    feedback: Mapped["InterviewFeedback | None"] = relationship(uselist=False, lazy="joined")


class InterviewFeedback(Base):
    __tablename__ = "interview_feedback"
    feedback_id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = mapped_column(ForeignKey("interviews.interview_id", ondelete="CASCADE"), unique=True)
    rating: Mapped[int] = mapped_column(SmallInteger)
    recommendation: Mapped[str] = mapped_column(Enum(*RECOMMENDATIONS, name="recommendation"))
    comments: Mapped[str | None] = mapped_column(Text)
    submitted_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    submitted_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_log"
    audit_id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    table_name: Mapped[str] = mapped_column(String(64))
    record_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(Enum("INSERT", "UPDATE", "DELETE", name="audit_action"))
    old_values: Mapped[dict | None] = mapped_column(JSON)
    new_values: Mapped[dict | None] = mapped_column(JSON)
    changed_by: Mapped[int | None] = mapped_column(Integer)
    changed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
