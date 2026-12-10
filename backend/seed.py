"""Load realistic demo data through the same service layer the API uses.

    python seed.py            # adds demo data if the database has no demo users yet
    python seed.py --reset    # SQLite only: wipes tables first (MySQL: re-run database/*.sql instead)

Demo logins (password for all: Password@123):
    admin@talentmatch.demo | priya.recruiter@talentmatch.demo | arjun.recruiter@talentmatch.demo
    asha.verma@talentmatch.demo (candidate) ... and 11 more candidates
"""
import random
import sys
from datetime import date, datetime, timedelta

from sqlalchemy import select, text

from app.bootstrap import ensure_reference_data
from app.core.database import Base, SessionLocal, engine, is_mysql
from app.models import (Application, Candidate, CandidateSkill, Certification, Education, Experience, InterviewFeedback,
                        Job, JobCertification, JobSkill, Recruiter, User)
from app.routers.auth import create_user
from app.routers.skills import get_or_create_skill
from app.services import workflow

PASSWORD = "Password@123"
rng = random.Random(42)

CANDIDATES = [
    # name, headline, location, relocate, years, degree, field, skills{name: proficiency}, certifications
    ("Asha Verma", "Backend engineer, Python & APIs", "Pune", False, 4.0, "bachelor", "Computer Science",
     {"Python": 5, "FastAPI": 4, "MySQL": 4, "Docker": 3, "REST API": 5, "Git": 4, "Pytest": 3}, ["AWS Certified Cloud Practitioner"]),
    ("Rohan Mehta", "Full-stack developer", "Mumbai", True, 3.0, "bachelor", "Information Technology",
     {"JavaScript": 5, "React": 5, "Node.js": 4, "MongoDB": 3, "HTML": 5, "CSS": 4, "Tailwind CSS": 4, "Git": 4}, []),
    ("Sneha Kulkarni", "Data analyst", "Pune", False, 2.0, "master", "Statistics",
     {"Python": 4, "SQL": 5, "Pandas": 4, "Tableau": 4, "Power BI": 4, "Excel": 5, "Data Analysis": 5}, ["Tableau Desktop Specialist"]),
    ("Vikram Singh", "DevOps engineer", "Bengaluru", True, 6.0, "bachelor", "Electronics",
     {"Docker": 5, "Kubernetes": 4, "AWS": 5, "Linux": 5, "CI/CD": 5, "Git": 4, "Python": 3},
     ["AWS Certified Solutions Architect", "CKA"]),
    ("Meera Nair", "ML engineer", "Hyderabad", True, 5.0, "master", "Computer Science",
     {"Python": 5, "Machine Learning": 5, "scikit-learn": 5, "TensorFlow": 4, "PyTorch": 4, "Pandas": 5, "NumPy": 5, "SQL": 4}, []),
    ("Karan Joshi", "Junior web developer", "Nagpur", True, 0.5, "bachelor", "Computer Applications",
     {"HTML": 4, "CSS": 4, "JavaScript": 3, "React": 2, "Git": 2}, []),
    ("Divya Reddy", "Java backend developer", "Hyderabad", False, 7.0, "bachelor", "Computer Science",
     {"Java": 5, "Spring Boot": 5, "MySQL": 4, "PostgreSQL": 4, "Microservices": 4, "Kafka": 3, "Docker": 3, "REST API": 5},
     ["Oracle Certified Professional Java SE"]),
    ("Arnav Gupta", "QA automation engineer", "Pune", False, 3.5, "bachelor", "Computer Science",
     {"Selenium": 5, "Python": 4, "Pytest": 4, "SQL": 3, "Agile": 4, "Git": 3}, ["ISTQB Foundation Level"]),
    ("Isha Patel", "Frontend developer", "Ahmedabad", True, 2.5, "bachelor", "Computer Engineering",
     {"React": 4, "TypeScript": 4, "JavaScript": 5, "CSS": 5, "Tailwind CSS": 4, "Figma": 3, "HTML": 5}, []),
    ("Nikhil Rao", "Backend developer", "Pune", False, 2.0, "bachelor", "Computer Science",
     {"Python": 4, "Django": 4, "PostgreSQL": 3, "SQL": 4, "Git": 3, "Docker": 2}, []),
    ("Pooja Desai", "Business analyst", "Mumbai", False, 5.0, "master", "Business Administration",
     {"SQL": 4, "Excel": 5, "Power BI": 4, "Communication": 5, "Agile": 4, "Project Management": 4}, ["PMI-PBA"]),
    ("Sahil Khan", "Cloud engineer", "Pune", True, 4.0, "bachelor", "Computer Science",
     {"AWS": 4, "Azure": 3, "Docker": 4, "Linux": 4, "Python": 3, "CI/CD": 3, "Git": 4}, ["AWS Certified Developer Associate"]),
]

JOBS = [
    # recruiter idx, title, location, remote, type, min exp, max exp, education, skills, certifications, description
    (0, "Backend Engineer (Python)", "Pune", False, "full_time", 2, 6, "bachelor",
     [("Python", "required"), ("FastAPI", "required"), ("MySQL", "required"), ("Docker", "preferred"), ("Pytest", "preferred")], [],
     "Design and build REST services for our hiring platform. You will own APIs end to end: schema design, performance, tests and deployment."),
    (0, "Data Analyst", "Pune", False, "full_time", 1, 4, "bachelor",
     [("SQL", "required"), ("Excel", "required"), ("Tableau", "preferred"), ("Power BI", "preferred"), ("Data Analysis", "required")], [],
     "Turn recruitment and operations data into dashboards and decisions. Work closely with hiring managers."),
    (0, "Machine Learning Engineer", "Hyderabad", True, "full_time", 3, 8, "master",
     [("Python", "required"), ("Machine Learning", "required"), ("scikit-learn", "required"), ("PyTorch", "preferred"), ("SQL", "preferred")], [],
     "Build ranking and recommendation models for candidate-job matching, from experiments to production."),
    (1, "Senior DevOps Engineer", "Bengaluru", False, "full_time", 5, 10, "bachelor",
     [("Docker", "required"), ("Kubernetes", "required"), ("AWS", "required"), ("CI/CD", "required"), ("Linux", "preferred")],
     ["AWS Certified Solutions Architect"], "Own our cloud infrastructure, pipelines and reliability targets."),
    (1, "Frontend Developer (React)", "Mumbai", True, "full_time", 1, 5, "bachelor",
     [("React", "required"), ("JavaScript", "required"), ("CSS", "required"), ("TypeScript", "preferred"), ("Tailwind CSS", "preferred")], [],
     "Craft fast, accessible interfaces for recruiters and candidates."),
    (1, "Java Backend Developer", "Hyderabad", False, "full_time", 4, 9, "bachelor",
     [("Java", "required"), ("Spring Boot", "required"), ("Microservices", "required"), ("Kafka", "preferred"), ("PostgreSQL", "preferred")], [],
     "Scale payment-grade services built on Spring Boot and Kafka."),
    (1, "QA Automation Engineer", "Pune", False, "contract", 2, 6, "bachelor",
     [("Selenium", "required"), ("Python", "required"), ("Pytest", "preferred"), ("Agile", "preferred")], [],
     "Build and maintain end-to-end test suites for a fast-moving product."),
]

# (candidate index, job index, final stage)
OUTCOMES = [
    (0, 0, "selected"), (9, 0, "interview"), (7, 0, "shortlisted"), (3, 0, "rejected"), (1, 0, "applied"), (4, 0, "applied"),
    (2, 1, "selected"), (10, 1, "shortlisted"), (0, 1, "rejected"), (4, 1, "applied"),
    (4, 2, "interview"), (0, 2, "shortlisted"), (2, 2, "applied"), (11, 2, "applied"),
    (3, 3, "selected"), (11, 3, "interview"), (6, 3, "rejected"),
    (1, 4, "shortlisted"), (8, 4, "interview"), (5, 4, "applied"), (9, 4, "rejected"),
    (6, 5, "shortlisted"), (9, 5, "applied"),
    (7, 6, "selected"), (0, 6, "applied"), (9, 6, "shortlisted"),
]


def main(reset: bool = False):
    if reset:
        with SessionLocal() as probe:
            if is_mysql(probe):
                sys.exit("--reset is for SQLite only. For MySQL re-run database/01_schema.sql, 02_routines.sql, 03_seed.sql")
        Base.metadata.drop_all(engine)
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)

    with SessionLocal() as db:
        ensure_reference_data(db)
        if db.scalar(select(User).where(User.email == "admin@talentmatch.demo")):
            print("Demo data already present. Use --reset (SQLite) or reload the MySQL scripts to start over.")
            return

        create_user(db, "admin@talentmatch.demo", PASSWORD, "Admin User", "admin")
        recruiters = [
            create_user(db, "priya.recruiter@talentmatch.demo", PASSWORD, "Priya Sharma", "recruiter",
                        "Northwind Technologies", "Talent Acquisition Lead"),
            create_user(db, "arjun.recruiter@talentmatch.demo", PASSWORD, "Arjun Malhotra", "recruiter",
                        "Zenith Labs", "Senior Recruiter"),
        ]

        cands = []
        for name, headline, loc, reloc, yrs, deg, field, skills, certs in CANDIDATES:
            u = create_user(db, name.lower().replace(" ", ".") + "@talentmatch.demo", PASSWORD, name, "candidate")
            c = db.scalar(select(Candidate).where(Candidate.user_id == u.user_id))
            c.headline, c.location, c.open_to_relocation, c.total_experience_years = headline, loc, reloc, yrs
            c.summary = f"{headline} with {yrs:g} years of experience."
            db.add(Education(candidate_id=c.candidate_id, degree_level=deg, field_of_study=field,
                             institution=rng.choice(["COEP Pune", "IIT Bombay", "VJTI Mumbai", "NIT Nagpur", "BITS Pilani"]),
                             end_year=date.today().year - int(yrs) - 1))
            if yrs >= 1:
                db.add(Experience(candidate_id=c.candidate_id, title=headline.split(",")[0],
                                  company=rng.choice(["Infosys", "TCS", "Persistent", "Capgemini", "Startup Co"]),
                                  start_date=date.today() - timedelta(days=int(yrs * 365.25)), end_date=None,
                                  description="Delivered features, mentored juniors."))
            for sname, prof in skills.items():
                sk = get_or_create_skill(db, sname)
                db.add(CandidateSkill(candidate_id=c.candidate_id, skill_id=sk.skill_id, proficiency=prof,
                                      years_used=round(min(yrs, rng.uniform(1, max(yrs, 1.5))), 1)))
            for cname in certs:
                db.add(Certification(candidate_id=c.candidate_id, name=cname, year_obtained=date.today().year - rng.randint(0, 3)))
            cands.append(c)
        db.commit()

        jobs = []
        for ridx, title, loc, remote, etype, mn, mx, edu, skills, certs, desc in JOBS:
            rec = db.scalar(select(Recruiter).where(Recruiter.user_id == recruiters[ridx].user_id))
            j = Job(recruiter_id=rec.recruiter_id, company_id=rec.company_id, title=title, description=desc, location=loc,
                    is_remote=remote, employment_type=etype, min_experience=mn, max_experience=mx, required_education=edu,
                    salary_min=rng.choice([600000, 800000, 1000000]), salary_max=rng.choice([1400000, 1800000, 2400000]),
                    status="open", deadline=date.today() + timedelta(days=rng.randint(20, 60)))
            db.add(j)
            db.flush()
            for sname, imp in skills:
                j.skills.append(JobSkill(skill_id=get_or_create_skill(db, sname).skill_id, importance=imp))
            for cn in certs:
                j.certifications.append(JobCertification(name=cn))
            jobs.append(j)
        db.commit()

        slot = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(days=2, hours=1)
        for ci, ji, stage in OUTCOMES:
            cand, job = cands[ci], jobs[ji]
            rec_user = recruiters[JOBS[ji][0]]
            app = workflow.apply_to_job(db, cand, job, "I'm excited about this role and believe my background is a strong fit.",
                                        cand.user_id)
            if stage == "applied":
                continue
            if stage == "rejected":
                workflow.change_status(db, app, "rejected", rec_user.user_id)
                continue
            workflow.change_status(db, app, "shortlisted", rec_user.user_id)
            if stage == "shortlisted":
                continue
            iv = workflow.schedule_interview(db, app, rec_user, slot, 45, rng.choice(["online", "phone", "onsite"]),
                                             f"https://meet.talentmatch.demo/{rng.randint(100000, 999999)}", rec_user.user_id)
            slot += timedelta(hours=1)
            if stage == "interview":
                continue
            db.add(InterviewFeedback(interview_id=iv.interview_id, rating=5, recommendation="strong_hire",
                                     comments="Strong technical depth and clear communication.", submitted_by=rec_user.user_id))
            if not is_mysql(db):
                iv.status = "completed"
            db.commit()
            workflow.change_status(db, app, "selected", rec_user.user_id)

        # spread applications over the last 5 months so the trend charts have shape
        for a in db.scalars(select(Application)).all():
            when = datetime.now() - timedelta(days=rng.randint(0, 150), hours=rng.randint(0, 23))
            db.execute(text("UPDATE applications SET applied_at = :w WHERE application_id = :i"),
                       {"w": when, "i": a.application_id})
        db.commit()
        print(f"Seeded {len(cands)} candidates, {len(jobs)} jobs, {len(OUTCOMES)} applications.")
        print(f"Log in with any demo account, password: {PASSWORD}")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
