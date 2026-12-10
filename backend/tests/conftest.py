import os
import tempfile

# Use an isolated SQLite DB and upload dir for the whole test session (must be set before importing the app).
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.routers.auth import create_user
from app.bootstrap import ensure_reference_data


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:      # runs lifespan: create tables + reference data
        with SessionLocal() as db:
            create_user(db, "admin@test.com", "adminpass1", "Admin User", "admin")
        yield c


def _login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_h(client):
    return _login(client, "admin@test.com", "adminpass1")


@pytest.fixture(scope="session")
def recruiter_h(client):
    r = client.post("/api/auth/register", json={"email": "rec@test.com", "password": "password1", "full_name": "Riya Recruiter",
                                                "role": "recruiter", "company_name": "Acme Tech"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def other_recruiter_h(client):
    r = client.post("/api/auth/register", json={"email": "rec2@test.com", "password": "password1", "full_name": "Other Rec",
                                                "role": "recruiter", "company_name": "Globex"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def candidate_h(client):
    r = client.post("/api/auth/register", json={"email": "cand@test.com", "password": "password1", "full_name": "Chitra Candidate"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
