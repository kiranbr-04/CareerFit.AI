"""Job description parsing service extracting structured requirements and sentence evidence."""

from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional, Tuple

from app.database.schemas import JobDescriptionStructuredData, JobRequirementItem
from app.nlp.education_matcher import parse_education_qualifications
from app.nlp.requirement_classifier import classify_jd_requirement_sentence
from app.nlp.skill_extractor import extract_skills_and_keywords
from app.nlp.skill_normalizer import extract_taxonomy_matches
from app.services.text_preprocessor import clean_text, extract_years_of_experience_mentions

logger = logging.getLogger(__name__)

MANDATORY_SECTION_CUES = (
    "required", "requirements", "must have", "must-have", "minimum qualifications",
    "basic qualifications", "essential", "what you bring", "who you are", "qualifications",
    "education",
)
PREFERRED_SECTION_CUES = (
    "preferred", "nice to have", "nice-to-have", "bonus", "desired", "good to have",
    "plus", "additional qualifications", "optional",
)
RESPONSIBILITY_SECTION_CUES = (
    "responsibilities", "what you will do", "what you'll do", "duties", "role overview",
    "key responsibilities", "in this role", "day to day",
)


class JobDescriptionValidationError(ValueError):
    """Raised when a job description input is empty or too short."""


def _infer_job_title(lines: List[str], explicit_title: Optional[str] = None) -> str:
    if explicit_title and explicit_title.strip():
        return explicit_title.strip()[:255]

    for line in lines[:8]:
        match = re.match(r"^(?:job\s*title|position|role|title)\s*[:\-]\s*(.+)$", line, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:255]

    for line in lines[:5]:
        cleaned = re.sub(r"^[#*\-\s]+", "", line).strip()
        if 3 <= len(cleaned) <= 90 and not cleaned.lower().startswith(("about us", "we are", "overview", "company")):
            return cleaned[:255]

    return "Target Job Role"


def _classify_jd_lines(lines: List[str]) -> Tuple[List[str], List[str], List[str], List[str], List[dict]]:
    mandatory_lines: List[str] = []
    preferred_lines: List[str] = []
    responsibility_lines: List[str] = []
    general_lines: List[str] = []
    requirement_items: List[dict] = []

    current_bucket = "general"

    for raw_line in lines:
        line = re.sub(r"^[•\-\*\u2022\u25cf]+\s*", "", raw_line).strip()
        if not line:
            continue

        lowered = re.sub(r"[:\-]+$", "", line.lower()).strip()
        if len(lowered) <= 55:
            if any(cue in lowered for cue in PREFERRED_SECTION_CUES):
                current_bucket = "preferred"
                continue
            if any(cue in lowered for cue in MANDATORY_SECTION_CUES):
                current_bucket = "mandatory"
                continue
            if any(cue in lowered for cue in RESPONSIBILITY_SECTION_CUES):
                current_bucket = "responsibilities"
                continue

        importance, req_type = classify_jd_requirement_sentence(line, current_bucket)
        line_hits = extract_taxonomy_matches(line)
        skills_in_line = sorted(
            info["canonical"]
            for info in line_hits.values()
            if info["category"] in {"technical_skill", "tool_technology", "soft_skill"}
        )

        # Refine req_type to "tool" when all extracted skills on a skill line are tools/cloud
        if req_type == "skill" and line_hits:
            cats = {info["category"] for info in line_hits.values()}
            subs = {info["subcategory"] for info in line_hits.values()}
            if cats == {"tool_technology"} or subs <= {"development_tool", "cloud_technology"}:
                req_type = "tool"

        top_cat = next((info["subcategory"] for info in line_hits.values()), req_type)
        if req_type in {"qualification", "experience", "responsibility"}:
            top_cat = req_type

        if importance == "preferred":
            preferred_lines.append(line)
        elif importance == "mandatory":
            mandatory_lines.append(line)
        elif req_type == "responsibility":
            responsibility_lines.append(line)
        else:
            general_lines.append(line)

        if len(line) >= 8 and (
            skills_in_line
            or req_type in {"qualification", "experience", "responsibility", "tool"}
            or importance in {"mandatory", "preferred"}
        ):
            requirement_items.append(
                {
                    "requirement_text": line,
                    "requirement_type": req_type,
                    "importance_level": importance,
                    "category": top_cat,
                    "extracted_skills": skills_in_line,
                }
            )

    return mandatory_lines, preferred_lines, responsibility_lines, general_lines, requirement_items


def parse_job_description(raw_text: str, job_title_override: Optional[str] = None) -> dict:
    """Parse and structure a pasted job description into categorized, sentence-level requirements."""
    cleaned = clean_text(raw_text)
    if len(cleaned) < 30:
        raise JobDescriptionValidationError(
            "Job description is too short. Please paste the full job description (at least 30 characters)."
        )

    lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
    job_title = _infer_job_title(lines, job_title_override)

    mandatory_lines, preferred_lines, responsibility_lines, general_lines, req_items = _classify_jd_lines(lines)
    has_split = bool(mandatory_lines and preferred_lines)

    full_bundle = extract_skills_and_keywords(cleaned)

    mandatory_text = "\n".join(mandatory_lines)
    preferred_text = "\n".join(preferred_lines)
    general_text = "\n".join(general_lines + responsibility_lines)

    mandatory_hits = extract_taxonomy_matches(mandatory_text)
    preferred_hits = extract_taxonomy_matches(preferred_text)
    general_hits = extract_taxonomy_matches(general_text)

    required_technical: List[str] = []
    preferred_skills: List[str] = []
    tools_and_technologies: List[str] = list(full_bundle["tools_and_technologies"])

    seen_req: set[str] = set()
    seen_pref: set[str] = set()

    for key, info in full_bundle["taxonomy_hits"].items():
        canonical = info["canonical"]
        cat = info["category"]

        in_mandatory = key in mandatory_hits
        in_preferred = key in preferred_hits
        in_general = key in general_hits

        if cat in {"technical_skill", "tool_technology"}:
            if in_preferred and not in_mandatory and not in_general:
                if key not in seen_pref:
                    seen_pref.add(key)
                    preferred_skills.append(canonical)
            else:
                if key not in seen_req:
                    seen_req.add(key)
                    required_technical.append(canonical)

    # Structured education extraction separating mandatory vs preferred
    edu_mandatory = parse_education_qualifications(
        mandatory_lines + general_lines, is_jd=True, importance_override="mandatory"
    )
    edu_preferred = parse_education_qualifications(
        preferred_lines, is_jd=True, importance_override="preferred"
    )
    # Fallback across full text if no lines captured education
    edu_structured = edu_mandatory + [
        q for q in edu_preferred
        if (q["canonical_id"], q.get("academic_discipline")) not in {
            (m["canonical_id"], m.get("academic_discipline")) for m in edu_mandatory
        }
    ]
    if not edu_structured:
        edu_structured = parse_education_qualifications(lines, is_jd=True)

    required_qualifications = sorted({q["display_name"] for q in edu_structured if q["importance_level"] != "preferred"})
    preferred_qualifications = sorted({q["display_name"] for q in edu_structured if q["importance_level"] == "preferred"})

    req_years = extract_years_of_experience_mentions(mandatory_text or cleaned)
    pref_years = extract_years_of_experience_mentions(preferred_text) if preferred_text else None
    if pref_years is not None and req_years is not None and pref_years <= req_years:
        pref_years = None

    important_keywords = list(
        dict.fromkeys(
            required_technical
            + preferred_skills
            + required_qualifications
            + full_bundle["soft_skills"]
            + full_bundle["domain_keywords"]
        )
    )[:40]

    structured = JobDescriptionStructuredData(
        job_title=job_title,
        required_technical_skills=sorted(required_technical),
        preferred_skills=sorted(preferred_skills),
        required_qualifications=required_qualifications,
        preferred_qualifications=preferred_qualifications,
        education_structured=edu_structured,
        required_experience_years=req_years,
        preferred_experience_years=pref_years,
        responsibilities=responsibility_lines[:15],
        categorized_skills=full_bundle["categorized_skills"],
        tools_and_technologies=sorted(tools_and_technologies),
        soft_skills=full_bundle["soft_skills"],
        important_keywords=important_keywords,
        mandatory_requirements=mandatory_lines[:20],
        preferred_requirements=preferred_lines[:15],
        has_mandatory_preferred_split=has_split,
        requirement_items=[JobRequirementItem(**item) for item in req_items[:35]],
    )

    keyword_levels: Dict[str, str] = {}
    for key in full_bundle["taxonomy_hits"]:
        if key in mandatory_hits:
            keyword_levels[key] = "mandatory"
        elif key in preferred_hits and key not in general_hits:
            keyword_levels[key] = "preferred"
        else:
            keyword_levels[key] = "mandatory" if not has_split else "general"

    return {
        "title": job_title,
        "raw_text": cleaned,
        "structured_data": structured.model_dump(),
        "taxonomy_hits": full_bundle["taxonomy_hits"],
        "keyword_levels": keyword_levels,
        "domain_keywords": full_bundle["domain_keywords"],
    }
