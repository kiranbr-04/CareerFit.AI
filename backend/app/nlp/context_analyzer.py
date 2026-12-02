"""Context-based evidence analyzer classifying how a skill or requirement is mentioned in a resume."""

from __future__ import annotations

import re
from typing import Dict

NEGATION_PATTERN = re.compile(
    r"\b(no experience|never used|not familiar|lack(?:s|ing)?|without|haven't used|have not used|"
    r"no prior|no knowledge|not proficient|unlike|instead of)\b",
    re.IGNORECASE,
)
LEARNING_PATTERN = re.compile(
    r"\b(learning|currently learning|studying|coursework|self-taught|exploring|interested in|"
    r"aspiring|familiarizing|taking a course|bootcamp|tutorial|hobby|beginner)\b",
    re.IGNORECASE,
)
ACTION_EXPERIENCE_PATTERN = re.compile(
    r"\b(built|developed|architected|designed|implemented|deployed|engineered|maintained|optimized|"
    r"managed|led|delivered|created|automated|migrated|integrated|scaled|production)\b",
    re.IGNORECASE,
)
UNCLEAR_PATTERN = re.compile(
    r"\b(assisted|observed|exposure|familiar|aware of|basic|some|helped with|participated)\b",
    re.IGNORECASE,
)


def classify_sentence_context(sentence: str, section_type: str) -> Dict[str, object]:
    """
    Classify how a skill or requirement is evidenced in a resume sentence into one of 7 categories:
      - Demonstrated professional experience
      - Demonstrated internship experience
      - Demonstrated project experience
      - Skills-section mention
      - Learning or interest
      - Negated mention
      - Unclear evidence

    Returns classification plus structured numeric NLP features for ML classification.
    """
    sec = (section_type or "other").lower()
    text = (sentence or "").strip()

    is_negated = bool(NEGATION_PATTERN.search(text))
    is_learning = bool(LEARNING_PATTERN.search(text))
    has_action = bool(ACTION_EXPERIENCE_PATTERN.search(text))
    is_unclear = bool(UNCLEAR_PATTERN.search(text))

    if is_negated:
        classification = "Negated mention"
        exp_ctx_score = 0.0
        sec_score = 0.0
    elif is_learning:
        classification = "Learning or interest"
        exp_ctx_score = 0.25
        sec_score = 0.25
    elif sec == "internships" or re.search(r"\bintern(ship)?\b", text, re.IGNORECASE):
        if has_action or not is_unclear:
            classification = "Demonstrated internship experience"
            exp_ctx_score = 0.78
            sec_score = 0.80
        else:
            classification = "Unclear evidence"
            exp_ctx_score = 0.45
            sec_score = 0.55
    elif sec == "experience":
        if has_action or len(text.split()) >= 6:
            classification = "Demonstrated professional experience"
            exp_ctx_score = 1.0
            sec_score = 1.0
        else:
            classification = "Unclear evidence"
            exp_ctx_score = 0.50
            sec_score = 0.65
    elif sec == "projects":
        if has_action or len(text.split()) >= 5:
            classification = "Demonstrated project experience"
            exp_ctx_score = 0.72
            sec_score = 0.75
        else:
            classification = "Unclear evidence"
            exp_ctx_score = 0.45
            sec_score = 0.55
    elif sec == "skills":
        classification = "Skills-section mention"
        exp_ctx_score = 0.35
        sec_score = 0.45
    elif sec in {"education", "certifications"}:
        if is_unclear:
            classification = "Unclear evidence"
            exp_ctx_score = 0.40
            sec_score = 0.50
        else:
            classification = "Skills-section mention" if not has_action else "Demonstrated project experience"
            exp_ctx_score = 0.45 if not has_action else 0.68
            sec_score = 0.55
    elif sec == "summary" and has_action:
        classification = "Demonstrated professional experience"
        exp_ctx_score = 0.80
        sec_score = 0.75
    else:
        classification = "Unclear evidence"
        exp_ctx_score = 0.30
        sec_score = 0.35

    return {
        "evidence_classification": classification,
        "is_negated": is_negated,
        "is_learning": is_learning,
        "has_action_verb": has_action,
        "is_unclear_cue": is_unclear,
        "experience_context_score": exp_ctx_score,
        "evidence_section_score": sec_score,
    }
