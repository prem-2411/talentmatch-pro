from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.deps import get_current_user
from app.models import Candidate, Company, Recruiter, Role, User
from app.schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


def create_user(db: Session, email: str, password: str, full_name: str, role: str,
                company_name: str | None = None, job_title: str | None = None) -> User:
    role_row = db.scalar(select(Role).where(Role.name == role))
    if not role_row:
        raise HTTPException(500, f"Role '{role}' is not configured")
    if role == "recruiter" and not (company_name and company_name.strip()):
        raise HTTPException(422, "Recruiters must provide a company name")
    user = User(email=email.lower(), password_hash=hash_password(password), full_name=full_name.strip(), role_id=role_row.role_id)
    db.add(user)
    try:
        db.flush()
        if role == "candidate":
            db.add(Candidate(user_id=user.user_id))
        elif role == "recruiter":
            name = company_name.strip()
            company = db.scalar(select(Company).where(Company.name == name)) or Company(name=name)
            if company.company_id is None:
                db.add(company)
                db.flush()
            db.add(Recruiter(user_id=user.user_id, company_id=company.company_id, job_title=job_title))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    db.refresh(user)
    return user


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    user = create_user(db, body.email, body.password, body.full_name, body.role, body.company_name, body.job_title)
    return TokenOut(access_token=create_access_token(user.user_id, user.role_name), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    if not user.is_active:
        raise HTTPException(403, "This account has been deactivated")
    return TokenOut(access_token=create_access_token(user.user_id, user.role_name), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
