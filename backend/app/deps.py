from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db, is_mysql
from app.core.security import decode_token
from app.models import Candidate, Recruiter, User

bearer = HTTPBearer(auto_error=False)


def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    unauth = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if not creds:
        raise unauth
    payload = decode_token(creds.credentials)
    if not payload:
        raise unauth
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise unauth
    if is_mysql(db):  # let DB triggers record who is making changes in this request
        db.execute(text("SET @app_user_id = :uid"), {"uid": user.user_id})
    return user


def require_roles(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role_name not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have permission to do that")
        return user
    return checker


def current_candidate(user: User = Depends(require_roles("candidate")), db: Session = Depends(get_db)) -> Candidate:
    cand = db.query(Candidate).filter(Candidate.user_id == user.user_id).first()
    if not cand:
        raise HTTPException(404, "Candidate profile not found")
    return cand


def current_recruiter(user: User = Depends(require_roles("recruiter")), db: Session = Depends(get_db)) -> Recruiter:
    rec = db.query(Recruiter).filter(Recruiter.user_id == user.user_id).first()
    if not rec:
        raise HTTPException(404, "Recruiter profile not found")
    return rec
