"""Idempotent reference data (roles + skills catalogue). Runs at startup, safe alongside database/03_seed.sql."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Role, Skill

ROLES = ["admin", "recruiter", "candidate"]

SKILLS = {
    "Language": ["Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go"],
    "Database": ["SQL", "MySQL", "PostgreSQL", "MongoDB", "Redis"],
    "Frontend": ["React", "Angular", "Vue.js", "HTML", "CSS", "Tailwind CSS"],
    "Backend": ["Node.js", "FastAPI", "Django", "Flask", "Spring Boot", "REST API", "GraphQL", "Kafka", "Microservices"],
    "DevOps": ["Docker", "Kubernetes", "Git", "CI/CD", "Linux"],
    "Cloud": ["AWS", "Azure", "GCP"],
    "Data": ["Pandas", "NumPy", "scikit-learn", "TensorFlow", "PyTorch", "Machine Learning", "Data Analysis",
             "Power BI", "Tableau", "Excel", "Plotly"],
    "Testing": ["Pytest", "Selenium"],
    "Process": ["Agile", "Scrum"],
    "Soft skill": ["Communication", "Leadership", "Project Management"],
    "Design": ["Figma"],
    "Security": ["Cybersecurity", "Networking"],
}


def ensure_reference_data(db: Session) -> None:
    have_roles = set(db.scalars(select(Role.name)).all())
    for r in ROLES:
        if r not in have_roles:
            db.add(Role(name=r))
    have_skills = {s.lower() for s in db.scalars(select(Skill.name)).all()}
    for cat, names in SKILLS.items():
        for n in names:
            if n.lower() not in have_skills:
                db.add(Skill(name=n, category=cat))
    db.commit()
