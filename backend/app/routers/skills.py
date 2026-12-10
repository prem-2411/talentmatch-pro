from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import get_current_user, require_roles
from app.models import Skill, User
from app.schemas import SkillIn, SkillOut
from app.services.matching import normalize_skill

router = APIRouter(prefix="/api/skills", tags=["skills"])


def get_or_create_skill(db: Session, name: str, category: str | None = None) -> Skill:
    clean = " ".join(name.strip().split())
    existing = db.scalar(select(Skill).where(Skill.name == clean))
    if existing:
        return existing
    canon = normalize_skill(clean)
    for s in db.scalars(select(Skill)).all():           # match case-insensitively / via aliases
        if normalize_skill(s.name) == canon:
            return s
    skill = Skill(name=clean, category=category)
    db.add(skill)
    db.flush()
    return skill


@router.get("", response_model=list[SkillOut])
def list_skills(q: str | None = None, limit: int = Query(50, le=200), _: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    stmt = select(Skill).order_by(Skill.name).limit(limit)
    if q:
        stmt = select(Skill).where(Skill.name.like(f"%{q}%")).order_by(Skill.name).limit(limit)
    return db.scalars(stmt).all()


@router.post("", response_model=SkillOut, status_code=201)
def create_skill(body: SkillIn, _: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    skill = get_or_create_skill(db, body.name, body.category)
    db.commit()
    return skill
