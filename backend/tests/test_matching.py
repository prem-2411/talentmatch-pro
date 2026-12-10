from app.services.matching import (CandidateProfile, JobRequirements, compute_match, normalize_skill)

W = {"skills": 40, "experience": 25, "education": 15, "certifications": 10, "location": 10}


def job(**kw):
    base = dict(required_skills=["Python", "SQL"], preferred_skills=["Docker"], min_experience=3,
                education_rank=3, certifications=["AWS Certified"], location="Pune", is_remote=False)
    base.update(kw)
    return JobRequirements(**base)


def test_perfect_candidate_scores_100():
    c = CandidateProfile(skills={"python": 5, "sql": 5, "docker": 5}, experience_years=5, education_rank=4,
                         certifications=["AWS Certified Solutions Architect"], location="Pune")
    r = compute_match(c, job(), W)
    assert r["total"] == 100.0
    assert set(r["breakdown"]) == {"skills", "experience", "education", "certifications", "location"}


def test_empty_candidate_scores_low_but_not_negative():
    r = compute_match(CandidateProfile(), job(), W)
    assert 0 <= r["total"] < 20
    assert r["breakdown"]["skills"]["missing"] == ["python", "sql"]


def test_missing_skills_are_explained():
    c = CandidateProfile(skills={"python": 3}, experience_years=3, education_rank=3,
                         certifications=["AWS Certified"], location="Pune")
    r = compute_match(c, job(), W)
    assert r["breakdown"]["skills"]["matched"] == ["python"]
    assert r["breakdown"]["skills"]["missing"] == ["sql"]
    assert r["breakdown"]["skills"]["score"] < 60


def test_proficiency_changes_score():
    low = compute_match(CandidateProfile(skills={"python": 1, "sql": 1}), job(), W)
    high = compute_match(CandidateProfile(skills={"python": 5, "sql": 5}), job(), W)
    assert high["total"] > low["total"]


def test_experience_ratio_and_overqualification():
    j = job(min_experience=4, max_experience=6)
    half = compute_match(CandidateProfile(experience_years=2), j, W)["breakdown"]["experience"]["score"]
    senior = compute_match(CandidateProfile(experience_years=15), j, W)["breakdown"]["experience"]["score"]
    assert half == 50.0
    assert senior == 90.0


def test_education_gap_penalty():
    j = job(education_rank=4)
    assert compute_match(CandidateProfile(education_rank=3), j, W)["breakdown"]["education"]["score"] == 50.0
    assert compute_match(CandidateProfile(education_rank=2), j, W)["breakdown"]["education"]["score"] == 0.0


def test_location_rules():
    c = CandidateProfile(location="Delhi")
    assert compute_match(c, job(is_remote=True), W)["breakdown"]["location"]["score"] == 100
    assert compute_match(c, job(), W)["breakdown"]["location"]["score"] == 0
    c.open_to_relocation = True
    assert compute_match(c, job(), W)["breakdown"]["location"]["score"] == 60


def test_aliases_normalise():
    assert normalize_skill("ReactJS") == "react"
    assert normalize_skill(" Postgres ") == "postgresql"


def test_weights_are_normalised():
    c = CandidateProfile(skills={"python": 5, "sql": 5, "docker": 5})
    r = compute_match(c, job(), {"skills": 4, "experience": 2.5, "education": 1.5, "certifications": 1, "location": 1})
    assert round(sum(x["weight"] for x in r["breakdown"].values())) == 100


def test_no_requirements_means_full_marks():
    r = compute_match(CandidateProfile(), JobRequirements(), W)
    assert r["total"] == 100.0
