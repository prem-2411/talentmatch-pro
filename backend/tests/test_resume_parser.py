from datetime import date

import fitz

from app.services.resume_parser import (estimate_experience_years, extract_skills, parse_resume_pdf,
                                        parse_resume_text)

KNOWN = ["Python", "SQL", "C++", "Node.js", "React", "Docker", "Go", "MySQL", "Machine Learning", "Git"]

RESUME = """Asha Verma
asha.verma@example.com | +91 98765 43210

Summary
Backend engineer with 4 years of experience building APIs.

Experience
Software Engineer, Acme Corp
Jan 2021 - Present
Built REST services in Python and MySQL, deployed with Docker.
Intern, Beta Labs
Jun 2020 - Dec 2020

Education
B.Tech in Computer Science, IIT Pune, 2020

Skills
Python, SQL, C++, ReactJS, Node.js, Git

Certifications
AWS Certified Cloud Practitioner
"""


def test_skill_extraction_handles_symbols_and_aliases():
    skills = extract_skills("Worked with C++, ReactJS and node.js. Will go to market.", KNOWN)
    assert "C++" in skills and "React" in skills and "Node.js" in skills
    assert "Go" not in skills            # lowercase 'go' in prose must not match


def test_full_resume_parse():
    p = parse_resume_text(RESUME, KNOWN)
    assert p["name"] == "Asha Verma"
    assert p["email"] == "asha.verma@example.com"
    assert {"Python", "SQL", "Docker", "MySQL", "Git"} <= set(p["skills"])
    assert p["education"][0]["degree_level"] == "bachelor"
    assert p["education"][0]["end_year"] == 2020
    assert p["certifications"] == ["AWS Certified Cloud Practitioner"]
    assert p["experience_years"] >= 4


def test_experience_union_of_overlapping_ranges():
    text = "Experience\nA\nJan 2020 - Dec 2021\nB\nJun 2021 - Dec 2022\nEducation\nB.Sc 2015 - 2019"
    assert estimate_experience_years(text, today=date(2026, 1, 1)) == 2.9  # Jan 2020 -> Dec 2022 (union), education ignored


def test_pdf_roundtrip():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 550, 780), RESUME, fontsize=10)
    data = doc.tobytes()
    text, parsed = parse_resume_pdf(data, KNOWN)
    assert "Asha Verma" in text
    assert "Python" in parsed["skills"]
