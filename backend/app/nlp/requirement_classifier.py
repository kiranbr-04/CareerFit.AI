"""NLP classification of job description sentences into mandatory, preferred, responsibility, and general."""

from __future__ import annotations

import re
from typing import Tuple

PREFERRED_CUES = re.compile(
    r"\b(preferred|nice to have|nice-to-have|bonus|a plus|is a plus|optional|desired|ideally|"
    r"familiarity with|exposure to|would be great|advantageous)\b",
    re.IGNORECASE,
)
MANDATORY_CUES = re.compile(
    r"\b(required|must have|must be|must hold|minimum|at least|essential|proficient in|strong experience|"
    r"solid experience|proven experience|hands-on experience|expertise in|mandatory|strictly)\b",
    re.IGNORECASE,
)
QUALIFICATION_CUES = re.compile(
    r"\b(bachelor|bachelor's|master|master's|phd|doctorate|degree|diploma|certification|certified|"
    r"bca|mca|b\.?tech|m\.?tech|b\.?sc|m\.?sc|b\.?e\.?|bba|bcom|mba|computer science|"
    r"computer applications|engineering|mathematics|statistics)\b",
    re.IGNORECASE,
)
EXPERIENCE_CUES = re.compile(
    r"\b(\d+\s*\+?\s*(?:years?|yrs?)|senior|mid-level|track record|experience building|years of experience)\b",
    re.IGNORECASE,
)
RESPONSIBILITY_CUES = re.compile(
    r"^(design|build|develop|architect|implement|maintain|collaborate|lead|write|deploy|optimize|mentor|own|manage|test)\b",
    re.IGNORECASE,
)


def classify_jd_requirement_sentence(sentence: str, section_bucket: str) -> Tuple[str, str]:
    """
    Classify a JD requirement sentence into (importance_level, requirement_type).
    importance_level: 'mandatory' | 'preferred' | 'general'
    requirement_type: 'qualification' | 'experience' | 'responsibility' | 'skill'
    """
    if PREFERRED_CUES.search(sentence):
        importance = "preferred"
    elif MANDATORY_CUES.search(sentence):
        importance = "mandatory"
    elif section_bucket == "preferred":
        importance = "preferred"
    elif section_bucket == "mandatory":
        importance = "mandatory"
    else:
        importance = "general"

    if QUALIFICATION_CUES.search(sentence):
        req_type = "qualification"
    elif EXPERIENCE_CUES.search(sentence) and section_bucket != "responsibilities":
        req_type = "experience"
    elif section_bucket == "responsibilities" or RESPONSIBILITY_CUES.search(sentence):
        req_type = "responsibility"
    else:
        req_type = "skill"

    return importance, req_type
