# TalentMatch Pro

Intelligent recruitment and applicant tracking: candidate profiles and PDF resume parsing, job posting, an **explainable weighted matching algorithm**, application pipeline, interview management, analytics dashboards and a DBMS layer with triggers, stored procedures, views, indexes and audit logging.

**Stack:** React + Vite + Tailwind · FastAPI · MySQL 8 · SQLAlchemy · Pandas · PyMuPDF · Plotly · Pytest

---

## Quick start

### Option A: fastest (no MySQL needed, SQLite)
```bash
# backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
DATABASE_URL=sqlite:///./dev.db python seed.py       # demo data
DATABASE_URL=sqlite:///./dev.db uvicorn app.main:app --reload
# frontend (new terminal)
cd frontend && npm install && npm run dev            # http://localhost:5173
```

### Option B: MySQL (what the project report describes)
```bash
mysql -u root -p < database/01_schema.sql
mysql -u root -p < database/02_routines.sql          # views, function, procedures, triggers
mysql -u root -p < database/03_seed.sql

cd backend
cp .env.example .env                                  # put your MySQL password in DATABASE_URL
pip install -r requirements.txt
python seed.py                                        # demo users, jobs, applications
uvicorn app.main:app --reload                         # API docs: http://localhost:8000/docs
cd ../frontend && npm install && npm run dev          # http://localhost:5173
```

### Option C: Docker
```bash
docker compose up --build
docker compose exec backend python seed.py
# open http://localhost:8080   (API docs: http://localhost:8000/docs)
```

### Demo logins (password for all: `Password@123`)
| Role | Email |
|---|---|
| Admin | `admin@talentmatch.demo` |
| Recruiter | `priya.recruiter@talentmatch.demo`, `arjun.recruiter@talentmatch.demo` |
| Candidate | `asha.verma@talentmatch.demo` (and 11 more, `firstname.lastname@talentmatch.demo`) |

The login page has one-click buttons for the demo accounts.

---

## Feature map

| Requirement | Where it lives |
|---|---|
| Secure registration, auth, RBAC | `backend/app/routers/auth.py`, `deps.py` (JWT + bcrypt, `require_roles`) |
| Candidate profile, skills, education, experience | `routers/candidates.py`, `frontend/src/pages/CandidateProfile.jsx` |
| Resume upload + information extraction | `services/resume_parser.py` (PyMuPDF), review-before-save flow in the profile page |
| Job posting, search, filters | `routers/jobs.py` (title/description/location/skill/type/remote filters + pagination) |
| Weighted matching, explainable ranking | `services/matching.py`, `GET /api/jobs/{id}/ranked-candidates` |
| Application tracking (applied → shortlisted → interview → selected / rejected) | `services/workflow.py`, `routers/applications.py` |
| Interview scheduling, feedback, evaluation | `routers/interviews.py` (double-booking protection, feedback gate before selection) |
| Analytics dashboards | `services/analytics.py` (Pandas) + Plotly charts |
| Audit logging, validation, procedures, triggers, indexing, transactions | `database/01_schema.sql`, `database/02_routines.sql` |

## The matching algorithm

Each candidate-job pair gets five component scores (0-100), combined with weights (default **skills 40, experience 25, education 15, certifications 10, location 10**, configurable in `.env` via `W_SKILLS` etc. and normalised automatically):

| Component | How it is scored |
|---|---|
| Skills | Required skills weigh 70%, nice-to-have 30%. Each matched skill earns 50%-100% credit depending on the candidate's proficiency (1-5). Aliases are normalised (`ReactJS` = `React`). |
| Experience | `years held / years required`, capped at 100%. Slightly reduced if far above the job's target range. |
| Education | Full marks at or above the required level; −50% per level below. |
| Certifications | Share of required certifications held (substring match). |
| Location | 100% same city or remote, 60% if open to relocation, otherwise 0. |

The result includes a per-component breakdown (matched skills, missing skills, plain-English detail) so recruiters can see *why* someone ranks where they do. In the UI this is the segmented bar: **segment width = weight, fill = score earned**. The score is stored on each application at apply-time, and recomputed live for browsing, recommendations and talent-pool search.

## Database design highlights

* **Normalised (3NF)** schema, 19 tables, InnoDB, utf8mb4, foreign keys with sensible cascades.
* **Validation** via `CHECK` constraints (ratings, proficiency, date ordering, salary ranges), `UNIQUE (job_id, candidate_id)` to prevent duplicate applications, `ENUM` stage columns.
* **Indexes:** `(status, posted_at)`, `(job_id, status)`, `(interviewer_id, scheduled_at)`, `FULLTEXT(title, description)`, skill lookups, audit lookups. Check with `EXPLAIN` in `database/demo_queries.sql`.
* **Triggers:** audit logging on users/jobs/applications/interviews/feedback; status history; a `BEFORE UPDATE` trigger enforces the legal stage transitions *inside the database*; a `BEFORE INSERT` trigger blocks applications to closed/expired jobs and interviews for non-shortlisted candidates; scheduling the first interview auto-advances the stage; feedback marks the interview completed.
* **Stored procedures:** `sp_apply_for_job`, `sp_update_application_status`, `sp_schedule_interview` (transaction, row lock, overlap check, rollback on error), `sp_hiring_funnel`; plus function `fn_candidate_experience_years`.
* **Views:** `vw_hiring_funnel`, `vw_skill_demand`, `vw_monthly_applications`, `vw_candidate_overview`.
* **Who made the change?** The API sets `@app_user_id` on the DB session for each request, and the triggers write it into `audit_log.changed_by`.
* When running on SQLite (quick start) there are no triggers, so `services/workflow.py` writes the same history/audit rows itself. Behaviour is identical for the user.

## API overview
Interactive docs at `/docs`. Main groups: `/api/auth`, `/api/candidates/me/*`, `/api/jobs`, `/api/applications`, `/api/interviews`, `/api/analytics`, `/api/admin`.

## Tests
```bash
cd backend && pytest -q                                     # SQLite, 27 tests
TEST_DATABASE_URL="mysql+pymysql://user:pass@localhost/talentmatch" pytest tests/test_api.py -q   # against real MySQL + triggers
```
Covers the matching algorithm (weights, aliases, edge cases), resume parsing (including a generated PDF), and the full API lifecycle: registration, role-based access, profile building, resume upload, job CRUD and ownership, apply, duplicate prevention, illegal transitions, interview clash detection, feedback gate, hidden feedback for candidates, analytics scoping, admin user control and audit log.
(The MySQL run recreates tables: use a scratch database. `01_schema.sql` drops and recreates everything.)

## Project layout
```
database/    01_schema.sql  02_routines.sql  03_seed.sql  demo_queries.sql
backend/     app/{core,routers,services}  models.py  schemas.py  seed.py  tests/
frontend/    src/{pages,components,lib}
docker-compose.yml
```

## Security notes
Passwords hashed with bcrypt; JWT access tokens; every endpoint checks role and ownership (a recruiter can only see their own jobs' applicants; candidates never see interview feedback); resume uploads are validated as PDFs and size-limited. **Before deploying:** set a strong `SECRET_KEY`, restrict `CORS_ORIGINS`, serve over HTTPS and change the demo passwords.

## Known limits (honest list)
* Resume parsing is rule-based. It works well on text-based PDFs with standard section headings, and always shows its results for review, but will miss unusual layouts. Scanned image PDFs need OCR (not included).
* No email notifications (status changes are visible in the app only).
* Changing a user's role after creation is intentionally unsupported.
