from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import require_roles
from app.models import Application, AuditLog, Candidate, Interview, Job, Role, User
from app.routers.auth import create_user
from app.schemas import AdminCreateUserIn, AdminUpdateUserIn, UserOut

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_only = require_roles("admin")


@router.get("/stats")
def stats(_: User = Depends(admin_only), db: Session = Depends(get_db)):
    def count(model, *where):
        return db.scalar(select(func.count()).select_from(model).where(*where)) or 0
    roles = dict(db.execute(select(Role.name, func.count(User.user_id)).join(User, User.role_id == Role.role_id).group_by(Role.name)).all())
    return {"users": roles, "jobs": count(Job), "open_jobs": count(Job, Job.status == "open"),
            "applications": count(Application), "interviews": count(Interview), "candidates": count(Candidate)}


@router.get("/users", response_model=list[UserOut])
def list_users(role: str | None = None, q: str | None = None, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(User).join(Role, Role.role_id == User.role_id).order_by(User.created_at.desc(), User.user_id.desc())
    if role:
        stmt = stmt.where(Role.name == role)
    if q:
        stmt = stmt.where(User.email.like(f"%{q}%") | User.full_name.like(f"%{q}%"))
    return db.scalars(stmt.limit(500)).unique().all()


@router.post("/users", response_model=UserOut, status_code=201)
def create(body: AdminCreateUserIn, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    return create_user(db, body.email, body.password, body.full_name, body.role, body.company_name)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: AdminUpdateUserIn, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    if user.user_id == me.user_id and (body.is_active is False or (body.role and body.role != "admin")):
        raise HTTPException(400, "You cannot deactivate or demote your own account")
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.role and body.role != user.role_name:
        raise HTTPException(400, "Changing a user's role is not supported. Create a new account with the right role")
    db.commit()
    db.refresh(user)
    return user


@router.get("/audit-log")
def audit_log(table: str | None = None, action: str | None = None, limit: int = Query(100, le=500), offset: int = 0,
              _: User = Depends(admin_only), db: Session = Depends(get_db)):
    stmt = select(AuditLog).order_by(AuditLog.audit_id.desc())
    if table:
        stmt = stmt.where(AuditLog.table_name == table)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    rows = db.scalars(stmt.offset(offset).limit(limit)).all()
    users = {u.user_id: u.full_name for u in db.scalars(select(User).where(User.user_id.in_({r.changed_by for r in rows if r.changed_by}))).unique().all()} if rows else {}
    return [{"audit_id": r.audit_id, "table_name": r.table_name, "record_id": r.record_id, "action": r.action,
             "old_values": r.old_values, "new_values": r.new_values, "changed_by": r.changed_by,
             "changed_by_name": users.get(r.changed_by), "changed_at": r.changed_at.isoformat() if r.changed_at else None}
            for r in rows]
