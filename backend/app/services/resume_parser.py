"""Resume parsing: PDF -> text (PyMuPDF) -> structured fields (rule based, best effort)."""
from __future__ import annotations

import re
from datetime import date
from typing import Iterable

from app.services.matching import SKILL_ALIASES, normalize_skill

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

SECTION_HEADERS = {
    "experience": r"(work\s+|professional\s+)?(experience|employment( history)?|work history)",
    "education": r"education(al)?( qualifications?| background)?|academics?",
    "skills": r"(technical\s+|key\s+)?skills|technologies|core competencies",
    "certifications": r"certifications?|licenses?( & certifications?)?|courses",
    "projects": r"projects?",
    "summary": r"(professional\s+)?summary|objective|profile|about( me)?",
}

DEGREE_PATTERNS = [
    ("doctorate", r"\b(ph\.?\s?d|doctorate|doctor of philosophy)\b"),
    ("master", r"\b(master'?s?|m\.?\s?tech|m\.?\s?sc|mba|mca|m\.?\s?e\.|m\.?s\.? in)\b"),
    ("bachelor", r"\b(bachelor'?s?|b\.?\s?tech|b\.?\s?sc|b\.?\s?e\.|bca|b\.?\s?com|b\.?\s?a\.|bba)\b"),
    ("diploma", r"\bdiploma\b"),
    ("high_school", r"\b(high school|hsc|ssc|12th|10th|secondary school)\b"),
]
DEGREE_RANK = {"high_school": 1, "diploma": 2, "bachelor": 3, "master": 4, "doctorate": 5}


def extract_text(data: bytes) -> str:
    import fitz  # PyMuPDF

    with fitz.open(stream=data, filetype="pdf") as doc:
        return "\n".join(page.get_text("text") for page in doc).strip()


def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in text.splitlines():
        stripped = line.strip().strip(":").strip()
        matched = None
        if 0 < len(stripped) <= 40:
            for name, pattern in SECTION_HEADERS.items():
                if re.fullmatch(pattern, stripped, re.IGNORECASE):
                    matched = name
                    break
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def extract_skills(text: str, known_skills: Iterable[str]) -> list[str]:
    found: list[str] = []
    known = list(known_skills)
    lookup = {normalize_skill(k): k for k in known}
    candidates = {k.lower(): k for k in known}
    for alias, canon in SKILL_ALIASES.items():
        if canon in lookup:
            candidates.setdefault(alias, lookup[canon])
    for term, canonical in candidates.items():
        flags = 0 if len(term) <= 2 else re.IGNORECASE
        pattern = r"(?<![A-Za-z0-9+#])" + re.escape(term if flags else canonical) + r"(?![A-Za-z0-9+#])"
        if re.search(pattern, text, flags) and canonical not in found:
            found.append(canonical)
    return sorted(found, key=str.lower)


def extract_education(text: str) -> list[dict]:
    results, seen = [], set()
    for line in text.splitlines():
        for level, pattern in DEGREE_PATTERNS:
            m = re.search(pattern, line, re.IGNORECASE)
            if not m:
                continue
            field = None
            fm = re.search(r"\b(?:in|of)\s+([A-Z][A-Za-z&,\- ]{3,50}?)(?=\s*(?:[,|\-–(]|\d{4}|$))", line[m.end() - 1:])
            if fm:
                field = fm.group(1).strip()
            year = re.findall(r"\b(19[89]\d|20[0-4]\d)\b", line)
            end_year = int(year[-1]) if year else None
            key = (level, field, end_year)
            if key not in seen:
                seen.add(key)
                results.append({"degree_level": level, "field_of_study": field, "end_year": end_year})
            break
    return results


def _parse_month_year(month: str | None, year: str) -> date:
    return date(int(year), MONTHS.get((month or "jan")[:3].lower(), 1), 1)


DATE_RANGE = re.compile(
    r"(?:(?P<m1>[A-Za-z]{3,9})\.?,?\s+)?(?P<y1>(?:19|20)\d{2})\s*(?:-|–|—|to)\s*"
    r"(?:(?P<m2>[A-Za-z]{3,9})\.?,?\s+)?(?P<y2>(?:19|20)\d{2}|present|current|now|till date)",
    re.IGNORECASE)


def estimate_experience_years(text: str, today: date | None = None) -> float:
    today = today or date.today()
    sections = split_sections(text)
    exp_text = sections.get("experience", "")
    explicit = [float(x) for x in re.findall(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:professional\s+)?experience", text, re.IGNORECASE)]
    intervals: list[tuple[date, date]] = []
    for m in DATE_RANGE.finditer(exp_text):
        m1 = m.group("m1") if (m.group("m1") or "")[:3].lower() in MONTHS else None
        start = _parse_month_year(m1, m.group("y1"))
        y2 = m.group("y2").lower()
        if y2.isdigit():
            m2 = m.group("m2") if (m.group("m2") or "")[:3].lower() in MONTHS else None
            end = _parse_month_year(m2, y2)
            if m2 is None:
                end = date(int(y2), 12, 1)
        else:
            end = today
        if end > today:
            end = today
        if end >= start:
            intervals.append((start, end))
    months = 0
    if intervals:                                              # union of intervals, so overlaps count once
        intervals.sort()
        cur_s, cur_e = intervals[0]
        for s, e in intervals[1:]:
            if s <= cur_e:
                cur_e = max(cur_e, e)
            else:
                months += (cur_e.year - cur_s.year) * 12 + cur_e.month - cur_s.month
                cur_s, cur_e = s, e
        months += (cur_e.year - cur_s.year) * 12 + cur_e.month - cur_s.month
    computed = round(months / 12, 1)
    return round(max([computed] + explicit), 1) if (intervals or explicit) else 0.0


def extract_certifications(text: str) -> list[str]:
    sections = split_sections(text)
    certs: list[str] = []
    for line in sections.get("certifications", "").splitlines():
        line = re.sub(r"^[\s•\-\*▪●·]+", "", line).strip()
        if 3 <= len(line) <= 120:
            certs.append(line)
    if not certs:
        for line in text.splitlines():
            if re.search(r"\bcertified\b|\bcertification\b", line, re.IGNORECASE) and len(line) <= 120:
                certs.append(re.sub(r"^[\s•\-\*▪●·]+", "", line).strip())
    return certs[:10]


def parse_resume_text(text: str, known_skills: Iterable[str]) -> dict:
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone = re.search(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)\d{3,5}[\s-]?\d{3,5}", text)
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    name = first if (0 < len(first.split()) <= 5 and "@" not in first and not re.search(r"\d", first)) else None
    sections = split_sections(text)
    skill_scope = text
    return {
        "name": name,
        "email": email.group(0) if email else None,
        "phone": phone.group(0).strip() if phone else None,
        "skills": extract_skills(skill_scope, known_skills),
        "education": extract_education(sections.get("education", "") or text),
        "experience_years": estimate_experience_years(text),
        "certifications": extract_certifications(text),
    }


def parse_resume_pdf(data: bytes, known_skills: Iterable[str]) -> tuple[str, dict]:
    text = extract_text(data)
    return text, parse_resume_text(text, known_skills)
