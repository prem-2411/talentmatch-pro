"""Weighted candidate-job matching with explainable output.

Five components, each scored 0-100, combined with configurable weights
(default: skills 40, experience 25, education 15, certifications 10, location 10).
Pure functions: no database access, so the algorithm is easy to unit test.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.config import settings

EDU_RANK = {"high_school": 1, "diploma": 2, "bachelor": 3, "master": 4, "doctorate": 5}
EDU_LABEL = {1: "high school", 2: "diploma", 3: "bachelor's", 4: "master's", 5: "doctorate"}

SKILL_ALIASES = {
    "js": "javascript", "ts": "typescript", "reactjs": "react", "react.js": "react", "node": "node.js",
    "nodejs": "node.js", "postgres": "postgresql", "sklearn": "scikit-learn", "ml": "machine learning",
    "vue": "vue.js", "vuejs": "vue.js", "tailwind": "tailwind css", "golang": "go", "k8s": "kubernetes",
    "restful api": "rest api", "rest apis": "rest api", "ci cd": "ci/cd", "springboot": "spring boot",
}


def normalize_skill(name: str) -> str:
    n = " ".join(name.strip().lower().split())
    return SKILL_ALIASES.get(n, n)


@dataclass
class CandidateProfile:
    skills: dict[str, int] = field(default_factory=dict)   # normalized name -> proficiency 1..5
    experience_years: float = 0.0
    education_rank: int = 0                                # 0 = unknown
    certifications: list[str] = field(default_factory=list)
    location: str | None = None
    open_to_relocation: bool = False


@dataclass
class JobRequirements:
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    min_experience: float = 0.0
    max_experience: float | None = None
    education_rank: int = 0                                # 0 = no requirement
    certifications: list[str] = field(default_factory=list)
    location: str | None = None
    is_remote: bool = False


def _component(score: float, weight: float, detail: str, **extra) -> dict:
    score = max(0.0, min(100.0, score))
    return {"score": round(score, 1), "weight": weight, "points": 0.0, "detail": detail, **extra}


def _skill_credit(proficiency: int) -> float:
    """Proficiency 1..5 earns 50%..100% credit for a matched skill."""
    p = max(1, min(5, proficiency or 3))
    return 0.5 + 0.125 * (p - 1)


def score_skills(c: CandidateProfile, j: JobRequirements, weight: float) -> dict:
    req = [normalize_skill(s) for s in j.required_skills]
    pref = [normalize_skill(s) for s in j.preferred_skills]
    if not req and not pref:
        return _component(100, weight, "Job lists no specific skills", matched=[], missing=[])

    def coverage(names: list[str]) -> tuple[float, list[str], list[str]]:
        if not names:
            return 1.0, [], []
        matched = [n for n in names if n in c.skills]
        credit = sum(_skill_credit(c.skills[n]) for n in matched)
        return credit / len(names), matched, [n for n in names if n not in c.skills]

    req_cov, req_m, req_x = coverage(req)
    pref_cov, pref_m, pref_x = coverage(pref)
    if req and pref:
        ratio = 0.7 * req_cov + 0.3 * pref_cov
    else:
        ratio = req_cov if req else pref_cov
    detail = f"{len(req_m)}/{len(req)} required" if req else ""
    if pref:
        detail += (", " if detail else "") + f"{len(pref_m)}/{len(pref)} preferred"
    return _component(ratio * 100, weight, detail + " skills matched",
                      matched=req_m + pref_m, missing=req_x, missing_preferred=pref_x)


def score_experience(c: CandidateProfile, j: JobRequirements, weight: float) -> dict:
    yrs = c.experience_years or 0
    need = j.min_experience or 0
    if need <= 0:
        ratio, detail = 1.0, f"No minimum experience required ({yrs:g} yrs held)"
    else:
        ratio = min(yrs / need, 1.0)
        detail = f"{yrs:g} yrs vs {need:g} required"
    if j.max_experience is not None and yrs > j.max_experience + 3:
        ratio *= 0.9
        detail += " (above the target range)"
    return _component(ratio * 100, weight, detail)


def score_education(c: CandidateProfile, j: JobRequirements, weight: float) -> dict:
    if j.education_rank <= 0:
        return _component(100, weight, "No education requirement")
    gap = j.education_rank - c.education_rank
    ratio = 1.0 if gap <= 0 else max(0.0, 1 - 0.5 * gap)
    have = EDU_LABEL.get(c.education_rank, "none listed")
    return _component(ratio * 100, weight, f"{have} vs {EDU_LABEL[j.education_rank]} required")


def score_certifications(c: CandidateProfile, j: JobRequirements, weight: float) -> dict:
    if not j.certifications:
        return _component(100, weight, "No certifications required", matched=[], missing=[])
    held = [x.lower() for x in c.certifications]
    matched, missing = [], []
    for need in j.certifications:
        n = need.lower()
        (matched if any(n in h or h in n for h in held) else missing).append(need)
    return _component(100 * len(matched) / len(j.certifications), weight,
                      f"{len(matched)}/{len(j.certifications)} certifications held", matched=matched, missing=missing)


def score_location(c: CandidateProfile, j: JobRequirements, weight: float) -> dict:
    if j.is_remote:
        return _component(100, weight, "Remote role")
    if not j.location:
        return _component(100, weight, "No location specified")
    if c.location and c.location.strip().lower() == j.location.strip().lower():
        return _component(100, weight, f"Based in {j.location}")
    if c.open_to_relocation:
        return _component(60, weight, f"Open to relocating to {j.location}")
    return _component(0, weight, f"Located outside {j.location}, not open to relocation")


def compute_match(c: CandidateProfile, j: JobRequirements, weights: dict[str, float] | None = None) -> dict:
    """Return {"total": 0-100, "breakdown": {component: {...}}, "summary": str}."""
    w = dict(weights or settings.match_weights)
    total_w = sum(w.values()) or 1.0
    w = {k: v / total_w * 100 for k, v in w.items()}          # normalise to 100
    breakdown = {
        "skills": score_skills(c, j, w["skills"]),
        "experience": score_experience(c, j, w["experience"]),
        "education": score_education(c, j, w["education"]),
        "certifications": score_certifications(c, j, w["certifications"]),
        "location": score_location(c, j, w["location"]),
    }
    total = 0.0
    for comp in breakdown.values():
        comp["weight"] = round(comp["weight"], 1)
        comp["points"] = round(comp["score"] * comp["weight"] / 100, 1)
        total += comp["score"] * comp["weight"] / 100
    total = round(total, 2)
    strongest = max(breakdown.items(), key=lambda kv: kv[1]["points"])[0]
    weakest = min(breakdown.items(), key=lambda kv: kv[1]["score"])[0]
    label = "Strong match" if total >= 75 else "Good match" if total >= 55 else "Partial match" if total >= 35 else "Weak match"
    summary = f"{label}. Strongest area: {strongest}. Biggest gap: {weakest}."
    return {"total": total, "breakdown": breakdown, "summary": summary}


# ---- ORM adapters -------------------------------------------------------
def profile_from_candidate(cand) -> CandidateProfile:
    top = max((EDU_RANK.get(e.degree_level, 0) for e in cand.education), default=0)
    return CandidateProfile(
        skills={normalize_skill(cs.skill.name): cs.proficiency for cs in cand.skills},
        experience_years=float(cand.total_experience_years or 0),
        education_rank=top,
        certifications=[c.name for c in cand.certifications],
        location=cand.location,
        open_to_relocation=bool(cand.open_to_relocation),
    )


def requirements_from_job(job) -> JobRequirements:
    return JobRequirements(
        required_skills=[js.skill.name for js in job.skills if js.importance == "required"],
        preferred_skills=[js.skill.name for js in job.skills if js.importance == "preferred"],
        min_experience=float(job.min_experience or 0),
        max_experience=float(job.max_experience) if job.max_experience is not None else None,
        education_rank=EDU_RANK.get(job.required_education or "", 0),
        certifications=[c.name for c in job.certifications],
        location=job.location,
        is_remote=bool(job.is_remote),
    )


def match_candidate_to_job(cand, job) -> dict:
    return compute_match(profile_from_candidate(cand), requirements_from_job(job))
