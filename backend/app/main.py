from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (register tables)
from app.bootstrap import ensure_reference_data
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.routers import admin, analytics, applications, auth, candidates, interviews, jobs, skills


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(engine)      # MySQL schema comes from database/01_schema.sql
    with SessionLocal() as db:
        ensure_reference_data(db)
    yield


app = FastAPI(title="TalentMatch Pro API", version="1.0.0", lifespan=lifespan,
              description="Recruitment & applicant tracking with explainable candidate-job matching.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth, skills, candidates, jobs, applications, interviews, analytics, admin):
    app.include_router(r.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}
