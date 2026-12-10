from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import require_roles
from app.models import Recruiter, User
from app.services import analytics

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _scope(user: User, db: Session) -> int | None:
    if user.role_name == "admin":
        return None
    return db.scalar(select(Recruiter.recruiter_id).where(Recruiter.user_id == user.user_id))


@router.get("/overview")
def overview(user: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    return analytics.overview(db, _scope(user, db))


@router.get("/charts")
def charts(user: User = Depends(require_roles("recruiter", "admin")), db: Session = Depends(get_db)):
    return analytics.charts(db, _scope(user, db))
