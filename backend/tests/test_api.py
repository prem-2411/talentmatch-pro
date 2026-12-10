"""End-to-end API tests covering the full recruitment lifecycle and access control."""
from datetime import datetime, timedelta

import fitz

STATE: dict = {}


def future(hours=48):
    return (datetime.now() + timedelta(hours=hours)).replace(microsecond=0).isoformat()


# ---------------- auth ----------------
def test_register_duplicate_and_validation(client, candidate_h):
    r = client.post("/api/auth/register", json={"email": "cand@test.com", "password": "password1", "full_name": "Dup"})
    assert r.status_code == 409
    assert client.post("/api/auth/register", json={"email": "x@test.com", "password": "short", "full_name": "Xx"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "r3@test.com", "password": "password1", "full_name": "No Co",
                                                   "role": "recruiter"}).status_code == 422


def test_login_and_me(client, candidate_h):
    assert client.post("/api/auth/login", json={"email": "cand@test.com", "password": "wrongpass"}).status_code == 401
    me = client.get("/api/auth/me", headers=candidate_h).json()
    assert me["role_name"] == "candidate"
    assert client.get("/api/auth/me").status_code == 401


def test_role_based_access(client, candidate_h, recruiter_h):
    assert client.post("/api/jobs", headers=candidate_h, json={"title": "Hack", "description": "not allowed to post"}).status_code == 403
    assert client.get("/api/admin/users", headers=recruiter_h).status_code == 403
    assert client.get("/api/analytics/overview", headers=candidate_h).status_code == 403


# ---------------- candidate profile ----------------
def test_candidate_profile_building(client, candidate_h):
    r = client.put("/api/candidates/me", headers=candidate_h, json={"location": "Pune", "headline": "Backend dev", "open_to_relocation": False})
    assert r.status_code == 200 and r.json()["location"] == "Pune"
    for name, prof in [("Python", 5), ("SQL", 4), ("reactjs", 3)]:
        assert client.post("/api/candidates/me/skills", headers=candidate_h, json={"name": name, "proficiency": prof}).status_code == 201
    prof = client.get("/api/candidates/me", headers=candidate_h).json()
    assert {s["name"] for s in prof["skills"]} == {"Python", "SQL", "React"}   # alias merged into the existing React skill
    assert client.post("/api/candidates/me/education", headers=candidate_h,
                       json={"degree_level": "bachelor", "field_of_study": "CS", "end_year": 2020}).status_code == 201
    r = client.post("/api/candidates/me/experience", headers=candidate_h,
                    json={"title": "Dev", "company": "Beta", "start_date": "2021-01-01", "end_date": "2024-01-01"})
    assert r.status_code == 201
    assert 2.9 <= r.json()["total_experience_years"] <= 3.1
    bad = client.post("/api/candidates/me/experience", headers=candidate_h,
                      json={"title": "Dev", "company": "X", "start_date": "2022-01-01", "end_date": "2021-01-01"})
    assert bad.status_code == 422
    client.post("/api/candidates/me/certifications", headers=candidate_h, json={"name": "AWS Certified Cloud Practitioner"})


def test_resume_upload_and_confirm(client, candidate_h):
    doc = fitz.open(); page = doc.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 550, 780),
                        "Chitra Candidate\nchitra@example.com\n\nSkills\nPython, Docker, MySQL, FastAPI\n\nEducation\nM.Sc in Data Science, 2022\n", fontsize=11)
    r = client.post("/api/candidates/me/resume", headers=candidate_h, files={"file": ("cv.pdf", doc.tobytes(), "application/pdf")})
    assert r.status_code == 200, r.text
    parsed = r.json()
    assert {"Docker", "MySQL", "FastAPI"} <= set(parsed["skills"])
    assert parsed["education"][0]["degree_level"] == "master"
    assert client.post("/api/candidates/me/resume", headers=candidate_h,
                       files={"file": ("cv.txt", b"not a pdf", "text/plain")}).status_code == 415
    r = client.post("/api/candidates/me/resume/confirm", headers=candidate_h,
                    json={"skills": ["Docker", "MySQL", "FastAPI"], "education": parsed["education"], "certifications": []})
    assert r.status_code == 200
    names = {s["name"] for s in r.json()["skills"]}
    assert {"Docker", "MySQL", "FastAPI", "Python"} <= names
    assert any(e["degree_level"] == "master" for e in r.json()["education"])
    assert client.get("/api/candidates/me/resume/download", headers=candidate_h).status_code == 200


# ---------------- jobs ----------------
JOB = {"title": "Backend Engineer", "description": "Build APIs with Python and SQL for our platform.", "location": "Pune",
       "min_experience": 2, "required_education": "bachelor", "employment_type": "full_time",
       "skills": [{"name": "Python", "importance": "required"}, {"name": "SQL", "importance": "required"},
                  {"name": "Docker", "importance": "preferred"}], "certifications": []}


def test_job_crud_and_validation(client, recruiter_h, other_recruiter_h, candidate_h):
    assert client.post("/api/jobs", headers=recruiter_h, json={**JOB, "min_experience": 5, "max_experience": 2}).status_code == 422
    r = client.post("/api/jobs", headers=recruiter_h, json=JOB)
    assert r.status_code == 201, r.text
    STATE["job_id"] = r.json()["job_id"]
    assert r.json()["company"] == "Acme Tech"
    # ownership
    assert client.put(f"/api/jobs/{STATE['job_id']}", headers=other_recruiter_h, json=JOB).status_code == 403
    r = client.put(f"/api/jobs/{STATE['job_id']}", headers=recruiter_h, json={**JOB, "title": "Senior Backend Engineer"})
    assert r.json()["title"] == "Senior Backend Engineer"
    # second job that stays unapplied
    r2 = client.post("/api/jobs", headers=recruiter_h, json={**JOB, "title": "Data Analyst", "location": "Mumbai",
                                                             "skills": [{"name": "Tableau", "importance": "required"}]})
    STATE["job2"] = r2.json()["job_id"]
    # search with candidate sees personal match
    res = client.get("/api/jobs", headers=candidate_h, params={"q": "Backend"}).json()
    assert res["total"] == 1 and res["items"][0]["match"]["total"] > 60
    assert client.get("/api/jobs", headers=candidate_h, params={"skill": "Tableau"}).json()["total"] == 1
    assert client.get("/api/jobs", headers=candidate_h, params={"location": "Nowhere"}).json()["total"] == 0


def test_recommendations_sorted(client, candidate_h):
    recs = client.get("/api/candidates/me/recommendations", headers=candidate_h).json()
    assert recs[0]["match"]["total"] >= recs[-1]["match"]["total"]
    assert recs[0]["title"] == "Senior Backend Engineer"


# ---------------- application lifecycle ----------------
def test_full_lifecycle(client, candidate_h, recruiter_h, other_recruiter_h):
    jid = STATE["job_id"]
    r = client.post("/api/applications", headers=candidate_h, json={"job_id": jid, "cover_letter": "Hire me"})
    assert r.status_code == 201, r.text
    app = r.json()
    STATE["app_id"] = app["application_id"]
    assert app["status"] == "applied" and app["match_score"] > 60 and "skills" in app["score_breakdown"]
    assert client.post("/api/applications", headers=candidate_h, json={"job_id": jid}).status_code == 409   # duplicate

    aid = STATE["app_id"]
    # outsider recruiter cannot touch it
    assert client.patch(f"/api/applications/{aid}/status", headers=other_recruiter_h, json={"status": "shortlisted"}).status_code == 403
    # illegal jumps
    assert client.patch(f"/api/applications/{aid}/status", headers=recruiter_h, json={"status": "selected"}).status_code == 400
    assert client.patch(f"/api/applications/{aid}/status", headers=recruiter_h, json={"status": "interview"}).status_code == 400
    # interview before shortlisting is blocked
    assert client.post("/api/interviews", headers=recruiter_h,
                       json={"application_id": aid, "scheduled_at": future()}).status_code == 400

    assert client.patch(f"/api/applications/{aid}/status", headers=recruiter_h, json={"status": "shortlisted"}).json()["status"] == "shortlisted"

    # schedule -> auto-advance to interview
    when = future(72)
    r = client.post("/api/interviews", headers=recruiter_h, json={"application_id": aid, "scheduled_at": when,
                                                                  "duration_minutes": 60, "mode": "online", "location_or_link": "https://meet.test/x"})
    assert r.status_code == 201, r.text
    iid = r.json()["interview_id"]
    assert client.get(f"/api/applications/{aid}", headers=recruiter_h).json()["status"] == "interview"
    # overlapping slot for same interviewer is rejected
    clash = (datetime.fromisoformat(when) + timedelta(minutes=30)).isoformat()
    assert client.post("/api/interviews", headers=recruiter_h, json={"application_id": aid, "scheduled_at": clash}).status_code == 409
    # cannot select before feedback
    assert client.patch(f"/api/applications/{aid}/status", headers=recruiter_h, json={"status": "selected"}).status_code == 400

    # candidate sees the interview but never the feedback
    fb = client.post(f"/api/interviews/{iid}/feedback", headers=recruiter_h,
                     json={"rating": 5, "recommendation": "strong_hire", "comments": "Excellent"})
    assert fb.status_code == 201 and fb.json()["status"] == "completed"
    assert client.post(f"/api/interviews/{iid}/feedback", headers=recruiter_h, json={"rating": 4, "recommendation": "hire"}).status_code == 409
    cand_view = client.get("/api/interviews", headers=candidate_h).json()
    assert len(cand_view) == 1 and cand_view[0]["feedback"] is None
    mine = client.get("/api/applications/mine", headers=candidate_h).json()
    assert mine[0]["interviews"][0]["feedback"] is None
    assert client.get("/api/interviews", headers=recruiter_h).json()[0]["feedback"]["rating"] == 5

    assert client.patch(f"/api/applications/{aid}/status", headers=recruiter_h, json={"status": "selected"}).json()["status"] == "selected"
    # final stage: no way back
    assert client.patch(f"/api/applications/{aid}/status", headers=recruiter_h, json={"status": "rejected"}).status_code == 400

    hist = client.get(f"/api/applications/{aid}/history", headers=candidate_h).json()
    assert [h["new_status"] for h in hist] == ["applied", "shortlisted", "interview", "selected"]


def test_withdraw_rules(client, candidate_h):
    assert client.post("/api/applications", headers=candidate_h, json={"job_id": STATE["job2"]}).status_code == 201
    apps = client.get("/api/applications/mine", headers=candidate_h).json()
    pending = next(a for a in apps if a["job_id"] == STATE["job2"])
    assert client.delete(f"/api/applications/{pending['application_id']}", headers=candidate_h).status_code == 204
    done = next(a for a in apps if a["status"] == "selected")
    assert client.delete(f"/api/applications/{done['application_id']}", headers=candidate_h).status_code == 400


def test_closed_job_rejects_applications(client, recruiter_h, candidate_h):
    jid = STATE["job2"]
    assert client.delete(f"/api/jobs/{jid}", headers=recruiter_h).status_code == 204
    assert client.post("/api/applications", headers=candidate_h, json={"job_id": jid}).status_code == 400


# ---------------- ranking ----------------
def test_ranked_candidates(client, recruiter_h):
    r = client.get(f"/api/jobs/{STATE['job_id']}/ranked-candidates", headers=recruiter_h, params={"scope": "all"})
    assert r.status_code == 200
    row = r.json()[0]
    assert row["full_name"] == "Chitra Candidate" and row["application_status"] == "selected"
    assert set(row["breakdown"]) == {"skills", "experience", "education", "certifications", "location"}


# ---------------- analytics / admin ----------------
def test_analytics_scoped(client, recruiter_h, other_recruiter_h, admin_h):
    o = client.get("/api/analytics/overview", headers=recruiter_h).json()
    assert o["kpis"]["applications"] == 1 and o["kpis"]["hires"] == 1
    assert o["reached"] == {"applied": 1, "shortlisted": 1, "interview": 1, "selected": 1}
    assert o["conversion"]["overall_selection_rate"] == 100.0
    assert client.get("/api/analytics/overview", headers=other_recruiter_h).json()["kpis"]["applications"] == 0
    ch = client.get("/api/analytics/charts", headers=recruiter_h).json()
    assert set(ch) == {"funnel", "trends", "skills", "conversion"} and ch["funnel"]["data"]
    assert client.get("/api/analytics/overview", headers=admin_h).json()["kpis"]["applications"] == 1


def test_admin_functions(client, admin_h, recruiter_h):
    users = client.get("/api/admin/users", headers=admin_h).json()
    assert len(users) >= 4
    cand = next(u for u in users if u["email"] == "cand@test.com")
    assert client.patch(f"/api/admin/users/{cand['user_id']}", headers=admin_h, json={"is_active": False}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "cand@test.com", "password": "password1"}).status_code == 403
    client.patch(f"/api/admin/users/{cand['user_id']}", headers=admin_h, json={"is_active": True})
    me = next(u for u in users if u["email"] == "admin@test.com")
    assert client.patch(f"/api/admin/users/{me['user_id']}", headers=admin_h, json={"is_active": False}).status_code == 400
    log = client.get("/api/admin/audit-log", headers=admin_h, params={"table": "applications"}).json()
    assert len(log) >= 4 and {e["action"] for e in log} == {"INSERT", "UPDATE"}
    assert client.post("/api/admin/users", headers=admin_h, json={"email": "new@test.com", "password": "password1",
                                                                  "full_name": "New Admin", "role": "admin"}).status_code == 201
    assert client.get("/api/admin/stats", headers=admin_h).json()["applications"] >= 1
