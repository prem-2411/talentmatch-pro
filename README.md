# TalentMatch Pro

**An intelligent recruitment and applicant tracking system with explainable candidate-job matching.**

Candidates build profiles and upload resumes, recruiters post jobs and move applicants through a hiring pipeline, and admins monitor everything through an audit trail. Every match score is broken down so a recruiter can see *why* someone ranks where they do.

> **Live demo:** _add your link here after publishing `docs/` with GitHub Pages_ · **Demo logins:** see [below](#demo-logins)

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind-3-06B6D4?logo=tailwindcss&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8-4479A1?logo=mysql&logoColor=white)
![Tests](https://img.shields.io/badge/tests-27%20passing-2E8B57)

---

## Screenshots

**Recruiter pipeline** with the explainable match bar and per-component breakdown
![Recruiter pipeline](recruiter-pipeline.png)

<img width="2160" height="1650" alt="recruiter-pipeline" src="https://github.com/user-attachments/assets/94d78548-b4e7-4ab1-abf7-2ce701dff33b" />

**Candidate recommendations** ranked by personal match score
![Candidate recommendations](candidate-recommendations.png)

<img width="2160" height="1350" alt="candidate-recommendations" src="https://github.com/user-attachments/assets/698fb200-f35c-4ccc-997b-69e3825be300" />

**Recruitment analytics** (funnel, trends, skill demand, conversion)
![Analytics dashboard](analytics.png)

<img width="2160" height="1875" alt="analytics" src="https://github.com/user-attachments/assets/42a79df9-62bd-4f73-9c08-b7c667aad430" />

**Admin audit log** (written by database triggers)
![Audit log](audit-log.png)

<img width="2160" height="1350" alt="audit-log" src="https://github.com/user-attachments/assets/5fad0760-aea9-4c43-83d4-3a65756d6d6a" />

**Login**
![Login](login.png)

<img width="2160" height="1350" alt="login" src="https://github.com/user-attachments/assets/2ff1d02e-8398-428d-8c91-6dca26137c92" />

---

## Highlights

- **Explainable matching.** A weighted algorithm scores each candidate-job pair across skills (40%), experience (25%), education (15%), certifications (10%) and location (10%), and returns a per-component breakdown with matched and missing skills.
- **Resume parsing.** PDF resumes are read with PyMuPDF to extract skills, education, certifications and years of experience. Candidates review the results before anything is saved.
- **Full hiring pipeline.** Applied → Shortlisted → Interview → Selected / Rejected, with a status history, interview scheduling (double-booking protection) and feedback. A candidate cannot be selected before interview feedback is recorded.
- **Three role-based dashboards.** Candidate, recruiter and admin, with ownership checks on every endpoint (recruiters see only their own jobs' applicants; candidates never see internal feedback).
- **Recruitment analytics.** Hiring funnel, conversion rates, monthly trends, in-demand skills and per-job performance (Pandas + Plotly).
- **Database engineering.** Normalised MySQL schema with triggers, stored procedures, views, indexes, constraints, transactions and automatic audit logging.

## Architecture

```
React + Vite + Tailwind  ──►  FastAPI (JWT auth, RBAC)  ──►  MySQL 8
   (3 role dashboards)         ├─ matching engine (pure Python)    ├─ 18 tables, 4 views
                               ├─ resume parser (PyMuPDF)          ├─ 12 triggers
                               ├─ workflow rules + transactions    ├─ 4 stored procedures + 1 function
                               └─ analytics (Pandas, Plotly)       └─ audit_log, status history
```

## How the matching works

| Component | Weight | Scoring |
|---|---|---|
| Skills | 40 | Required skills count 70%, nice-to-have 30%. Each matched skill earns 50-100% credit by proficiency (1-5). Aliases are normalised (`ReactJS` = `React`). |
| Experience | 25 | Years held ÷ years required, capped at 100%. Slightly reduced when far above the target range. |
| Education | 15 | Full marks at or above the required level, −50% per level below. |
| Certifications | 10 | Share of required certifications held. |
| Location | 10 | 100% same city or remote, 60% if open to relocation, otherwise 0. |

Weights are configurable through environment variables and are normalised automatically. The algorithm is a pure function, covered by unit tests.

## Database design

- **Integrity:** foreign keys, `CHECK` constraints (ratings, proficiency, date and salary ordering), `UNIQUE (job_id, candidate_id)` to stop duplicate applications.
- **Triggers:** audit logging on users, jobs, applications, interviews and feedback; status history; the legal stage transitions are enforced *inside the database*; applications to closed or expired jobs are rejected; scheduling the first interview advances the stage.
- **Stored procedures:** `sp_apply_for_job`, `sp_update_application_status`, `sp_schedule_interview` (transaction, row lock, overlap check, rollback on error) and `sp_hiring_funnel`.
- **Views:** `vw_hiring_funnel`, `vw_skill_demand`, `vw_monthly_applications`, `vw_candidate_overview`.
- **Performance:** composite indexes on common lookups and a `FULLTEXT` index for job search.
- **Accountability:** the API passes the acting user to the database session so triggers record *who* made each change.

Demo queries for all of these are in [`database/demo_queries.sql`](database/demo_queries.sql).

## Getting started

### Option A: quick start (SQLite, no MySQL needed)
```bash
# Terminal 1: backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=sqlite:///./dev.db
python seed.py
uvicorn app.main:app --reload          # API docs at http://localhost:8000/docs

# Terminal 2: frontend
cd frontend
npm install
npm run dev                            # http://localhost:5173
```

### Option B: MySQL
```bash
mysql -u root -p < database/01_schema.sql
mysql -u root -p < database/02_routines.sql
mysql -u root -p < database/03_seed.sql
cd backend && cp .env.example .env     # set your password in DATABASE_URL
pip install -r requirements.txt && python seed.py
uvicorn app.main:app --reload
```

### Option C: Docker
```bash
docker compose up --build
docker compose exec backend python seed.py     # http://localhost:8080
```

### Demo logins
Password for every account: `Password@123`

| Role | Email |
|---|---|
| Admin | `admin@talentmatch.demo` |
| Recruiter | `priya.recruiter@talentmatch.demo` |
| Candidate | `asha.verma@talentmatch.demo` |

## Testing
```bash
cd backend && pytest -q
```
27 tests: the matching algorithm (weights, aliases, edge cases), resume parsing (including a generated PDF), and the full API lifecycle: role-based access, profile building, resume upload, apply, duplicate prevention, illegal stage transitions, interview clash detection, the feedback gate, analytics scoping and admin controls. The API tests also pass against a real MySQL-compatible server with all triggers active:
```bash
TEST_DATABASE_URL="mysql+pymysql://user:pass@localhost/scratch_db" pytest tests/test_api.py -q
```
(The schema script drops and recreates tables, so use a scratch database.)

## Browser demo (GitHub Pages)
[`docs/index.html`](docs/index.html) is a self-contained, browser-only demo of the matching and pipeline (no backend). To publish it: **Settings → Pages → Branch `main`, folder `/docs`**.

## Project structure
```
database/    01_schema.sql · 02_routines.sql · 03_seed.sql · demo_queries.sql
backend/     app/{core, routers, services} · models.py · schemas.py · seed.py · tests/
frontend/    src/{pages, components, lib}
docs/        index.html  (browser-only demo)
```

## Security
bcrypt password hashing, JWT access tokens, role and ownership checks on every endpoint, PDF-only size-limited uploads. Before any real deployment set a strong `SECRET_KEY`, restrict `CORS_ORIGINS`, use HTTPS and change the demo passwords.

## Limitations
- Resume parsing is rule-based. It works best on text-based PDFs with standard section headings and does not OCR scanned images.
- No email notifications yet.

## Possible next steps
Semantic skill matching with embeddings, OCR for scanned resumes, email and calendar integration, and CI with GitHub Actions.
