"""Recruitment analytics built with Pandas; charts are returned as Plotly figure JSON."""
from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Application, Interview, Job, JobSkill, Skill

STAGES = ["applied", "shortlisted", "interview", "selected", "rejected"]
PALETTE = {"applied": "#7C8B94", "shortlisted": "#2F6FBF", "interview": "#7A4FB5", "selected": "#2E8B57", "rejected": "#C4524A"}


def _jobs_filter(recruiter_id: int | None):
    return [Job.recruiter_id == recruiter_id] if recruiter_id else []


def _applications_df(db: Session, recruiter_id: int | None) -> pd.DataFrame:
    q = (select(Application.application_id, Application.job_id, Application.status, Application.match_score,
                Application.applied_at, Job.title.label("job_title"))
         .join(Job, Job.job_id == Application.job_id).where(*_jobs_filter(recruiter_id)))
    rows = db.execute(q).all()
    df = pd.DataFrame(rows, columns=["application_id", "job_id", "status", "match_score", "applied_at", "job_title"])
    if not df.empty:
        df["applied_at"] = pd.to_datetime(df["applied_at"])
        df["match_score"] = pd.to_numeric(df["match_score"])
    return df


def overview(db: Session, recruiter_id: int | None = None) -> dict:
    df = _applications_df(db, recruiter_id)
    open_jobs = db.scalar(select(func.count()).select_from(Job).where(Job.status == "open", *_jobs_filter(recruiter_id))) or 0
    total_jobs = db.scalar(select(func.count()).select_from(Job).where(*_jobs_filter(recruiter_id))) or 0
    iv_q = select(func.count()).select_from(Interview).join(Application, Application.application_id == Interview.application_id)
    if recruiter_id:
        iv_q = iv_q.join(Job, Job.job_id == Application.job_id).where(Job.recruiter_id == recruiter_id)
    upcoming = db.scalar(iv_q.where(Interview.status == "scheduled")) or 0

    counts = df["status"].value_counts().to_dict() if not df.empty else {}
    funnel = [{"stage": s, "count": int(counts.get(s, 0))} for s in STAGES]
    total = len(df)
    # cumulative funnel: an application that reached 'selected' also passed shortlisted/interview
    reached = {
        "applied": total,
        "shortlisted": int(sum(counts.get(s, 0) for s in ("shortlisted", "interview", "selected"))),
        "interview": int(sum(counts.get(s, 0) for s in ("interview", "selected"))),
        "selected": int(counts.get("selected", 0)),
    }
    conv = {
        "application_to_shortlist": round(100 * reached["shortlisted"] / total, 1) if total else 0.0,
        "shortlist_to_interview": round(100 * reached["interview"] / reached["shortlisted"], 1) if reached["shortlisted"] else 0.0,
        "interview_to_selected": round(100 * reached["selected"] / reached["interview"], 1) if reached["interview"] else 0.0,
        "overall_selection_rate": round(100 * reached["selected"] / total, 1) if total else 0.0,
    }

    monthly = []
    if not df.empty:
        g = df.assign(month=df["applied_at"].dt.strftime("%Y-%m")).groupby("month").agg(
            applications=("application_id", "count"), hires=("status", lambda s: int((s == "selected").sum())),
            avg_match_score=("match_score", "mean")).reset_index().sort_values("month")
        monthly = [{"month": r.month, "applications": int(r.applications), "hires": int(r.hires),
                    "avg_match_score": round(float(r.avg_match_score), 1) if pd.notna(r.avg_match_score) else None}
                   for r in g.itertuples()]

    by_job = []
    if not df.empty:
        g = df.groupby(["job_id", "job_title"]).agg(
            applicants=("application_id", "count"), selected=("status", lambda s: int((s == "selected").sum())),
            avg_match_score=("match_score", "mean")).reset_index().sort_values("applicants", ascending=False)
        by_job = [{"job_id": int(r.job_id), "job_title": r.job_title, "applicants": int(r.applicants),
                   "selected": int(r.selected), "conversion_pct": round(100 * r.selected / r.applicants, 1),
                   "avg_match_score": round(float(r.avg_match_score), 1) if pd.notna(r.avg_match_score) else None}
                  for r in g.head(10).itertuples()]

    sq = (select(Skill.name, func.count(JobSkill.job_id).label("jobs"))
          .join(JobSkill, JobSkill.skill_id == Skill.skill_id).join(Job, Job.job_id == JobSkill.job_id)
          .where(Job.status == "open", *_jobs_filter(recruiter_id)).group_by(Skill.name))
    skills_df = pd.DataFrame(db.execute(sq).all(), columns=["skill", "jobs"])
    top_skills = ([{"skill": r.skill, "jobs": int(r.jobs)} for r in skills_df.sort_values("jobs", ascending=False).head(10).itertuples()]
                  if not skills_df.empty else [])

    return {
        "kpis": {"open_jobs": int(open_jobs), "total_jobs": int(total_jobs), "applications": total,
                 "upcoming_interviews": int(upcoming), "hires": reached["selected"],
                 "avg_match_score": round(float(df["match_score"].mean()), 1) if total and df["match_score"].notna().any() else None},
        "funnel": funnel, "reached": reached, "conversion": conv, "monthly": monthly, "by_job": by_job, "top_skills": top_skills,
    }


def _fig_json(fig: go.Figure) -> dict:
    fig.update_layout(font=dict(family="Instrument Sans, system-ui, sans-serif", size=13, color="#1E2A2E"),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=48, r=16, t=16, b=40),
                      showlegend=False)
    return json.loads(fig.to_json())


def charts(db: Session, recruiter_id: int | None = None) -> dict:
    data = overview(db, recruiter_id)
    out: dict = {}

    reached = data["reached"]
    stages = ["applied", "shortlisted", "interview", "selected"]
    out["funnel"] = _fig_json(go.Figure(go.Funnel(
        y=[s.capitalize() for s in stages], x=[int(reached[s]) for s in stages],
        marker=dict(color=[PALETTE[s] for s in stages]), textinfo="value+percent initial")))

    m = data["monthly"]
    fig = go.Figure()
    fig.add_bar(x=[r["month"] for r in m], y=[r["applications"] for r in m], name="Applications", marker_color="#2F6FBF")
    fig.add_scatter(x=[r["month"] for r in m], y=[r["hires"] for r in m], name="Hires", mode="lines+markers",
                    line=dict(color="#2E8B57", width=3))
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.12), yaxis_title="Count")
    out["trends"] = _fig_json(fig)

    sk = list(reversed(data["top_skills"]))
    out["skills"] = _fig_json(go.Figure(go.Bar(
        x=[s["jobs"] for s in sk], y=[s["skill"] for s in sk], orientation="h", marker_color="#1F4D4A")))

    bj = data["by_job"]
    fig = go.Figure(go.Bar(x=[b["job_title"] for b in bj], y=[b["conversion_pct"] for b in bj],
                           marker_color="#7A4FB5", text=[f'{b["applicants"]} applicants' for b in bj]))
    fig.update_layout(yaxis_title="Selection rate (%)")
    out["conversion"] = _fig_json(fig)
    return out
