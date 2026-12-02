"""Resume file extraction (PyMuPDF PDF / python-docx DOCX) and structured section parsing."""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from app.database.schemas import ResumeStructuredData
from app.nlp.education_matcher import parse_education_qualifications
from app.nlp.skill_extractor import extract_skills_and_keywords
from app.services.docx_extractor import DOCXExtractionError, extract_docx_structured
from app.services.pdf_extractor import PDFExtractionError, extract_pdf_with_layout
from app.services.text_preprocessor import (
    clean_text,
    extract_masked_contact_info,
    extract_spacy_noun_phrases_and_entities,
    extract_years_of_experience_mentions,
    mask_candidate_name,
    redact_pii_from_text,
    sanitize_filename,
    split_into_sentences,
)

logger = logging.getLogger(__name__)

SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "about", "about me", "objective", "career objective", "profile summary"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tools & technologies", "skills & tools", "tech stack", "key skills"},
    "education": {"education", "academic background", "qualifications", "academic qualifications", "education & training", "academic details"},
    "experience": {"experience", "work experience", "employment history", "professional experience", "career history", "employment"},
    "internships": {"internships", "internship experience", "internship", "industrial training"},
    "projects": {
        "projects", "key projects", "academic projects", "personal projects", "selected projects",
        "technical projects", "major projects", "mini projects", "software projects",
        "capstone projects", "course projects", "relevant projects", "project work",
        "project experience", "notable projects", "featured projects", "academic & personal projects",
        "personal & academic projects",
    },
    "certifications": {"certifications", "licenses & certifications", "certificates", "licenses", "awards & certifications"},
}

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

DATE_RANGE_REGEX = re.compile(
    r"(?:(?P<sm>[A-Za-z]{3,9})\s*[.,]?\s*)?(?P<sy>(?:19|20)\d{2})\s*[-–—to]+\s*"
    r"(?:(?P<present>present|current|now|ongoing)|(?:(?P<em>[A-Za-z]{3,9})\s*[.,]?\s*)?(?P<ey>(?:19|20)\d{2}))",
    re.IGNORECASE,
)

DURATION_MONTHS_REGEX = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*[-]?\s*(months?|mos?)\b",
    re.IGNORECASE,
)


class ResumeValidationError(ValueError):
    """Raised when an uploaded resume fails validation or cannot be read."""


def _detect_section(line: str) -> Optional[str]:
    normalized = re.sub(r"[:\-_|•]+$", "", line.strip().lower()).strip()
    if not normalized or len(normalized) > 48:
        return None
    for section, headers in SECTION_HEADERS.items():
        if normalized in headers:
            return section
    # Catch heading variants like "Technical Projects:", "Work & Internship Experience", etc.
    words = normalized.split()
    if len(words) <= 5 and not DATE_RANGE_REGEX.search(line) and "|" not in line:
        if "project" in normalized:
            return "projects"
        if "internship" in normalized:
            return "internships"
        if "certification" in normalized or "certificate" in normalized:
            return "certifications"
        if "education" in normalized or "academic" in normalized:
            return "education"
        if "skill" in normalized or "tech stack" in normalized:
            return "skills"
        if "experience" in normalized or "employment" in normalized:
            return "experience"
    return None


def _split_pages_into_sections(pages: List[dict]) -> List[dict]:
    """
    Segment extracted pages into ordered sections while preserving page number
    and sentence-level source locations.
    """
    sections_list: List[dict] = []
    current_type = "header"
    current_title = "Header"
    current_lines: List[str] = []
    current_page = 1

    def flush():
        nonlocal current_lines
        content = "\n".join(current_lines).strip()
        if content:
            sents = split_into_sentences(content)
            sections_list.append(
                {
                    "section_type": current_type,
                    "title": current_title,
                    "content": content,
                    "page_number": current_page,
                    "sentences": [
                        {
                            "section_type": current_type,
                            "page_number": current_page,
                            "sentence_index": i,
                            "text": s,
                        }
                        for i, s in enumerate(sents)
                    ],
                }
            )
        current_lines = []

    for page in pages:
        page_num = page.get("page_number", 1)
        for raw_line in (page.get("text") or "").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            detected = _detect_section(line)
            if detected:
                flush()
                current_type = detected
                current_title = line.rstrip(": ").title()
                current_page = page_num
                continue
            if not current_lines:
                current_page = page_num
            current_lines.append(line)

    flush()
    return sections_list


def _extract_candidate_name(header_lines: List[str], full_text: str) -> Optional[str]:
    for line in header_lines[:5]:
        cleaned = line.strip()
        if "@" in cleaned or "http" in cleaned.lower() or re.search(r"\d{5,}", cleaned):
            continue
        if len(cleaned) < 3 or len(cleaned) > 60:
            continue
        if re.match(r"^[A-Za-z][A-Za-z.'\- ]{1,50}$", cleaned):
            words = cleaned.split()
            if 1 <= len(words) <= 4 and cleaned.lower() not in {"resume", "curriculum vitae", "cv"}:
                return cleaned

    spacy_info = extract_spacy_noun_phrases_and_entities(full_text[:600])
    for ent in spacy_info.get("entities", []):
        if ent.get("label") == "PERSON" and 2 <= len(ent.get("text", "").split()) <= 4:
            return ent["text"]
    return None


def _extract_location(header_lines: List[str]) -> Optional[str]:
    for line in header_lines[:6]:
        match = re.search(r"\b([A-Z][a-zA-Z.\- ]{1,25},\s*(?:[A-Z]{2}|[A-Z][a-zA-Z ]{2,20}))\b", line)
        if match:
            return match.group(1).strip()
    return None


def _looks_like_role_header(line: str) -> bool:
    """Detect whether a line in an experience section introduces a new job/internship role."""
    if DATE_RANGE_REGEX.search(line):
        return True
    if "|" in line and len(line.split()) <= 16:
        return True
    if re.search(r"\b(engineer|developer|intern|analyst|manager|consultant|architect|scientist|lead|associate)\b", line, re.IGNORECASE) and not re.match(r"^[•\-\*\u2022\u25cf]", line) and len(line.split()) <= 12:
        return True
    return False


def _looks_like_project_line(line: str) -> bool:
    """Detect project title lines that may appear without an explicit Projects header."""
    if re.search(r"\bintern(ship)?\b", line, re.IGNORECASE):
        return False
    if re.search(r"\b(engineer|developer|analyst|manager|consultant|architect|scientist|lead|associate)\b", line, re.IGNORECASE):
        return False
    if "|" in line and re.search(
        r"\b(system|application|app|portal|website|platform|engine|tool|dashboard|chatbot|detector|classifier|tracker|clone|management)\b",
        line,
        re.IGNORECASE,
    ):
        return True
    return False


def _separate_work_and_internships(
    work_lines: List[str], internship_lines: List[str], project_lines: List[str]
) -> Tuple[List[str], List[str], List[str], set[str], set[str]]:
    """
    Separate full-time employment lines from internship and project lines statefully.
    When an internship or project header appears inside Work Experience, its subsequent
    bullet lines stay attached to internships/projects until the next role header.
    """
    separated_work: List[str] = []
    separated_internships: List[str] = list(internship_lines)
    separated_projects: List[str] = list(project_lines)
    internship_line_set: set[str] = set(internship_lines)
    project_line_set: set[str] = set(project_lines)
    mode = "work"  # work | internship | project

    for line in work_lines:
        is_intern_mention = bool(re.search(r"\bintern(ship)?\b", line, re.IGNORECASE))
        is_proj_mention = _looks_like_project_line(line)
        is_role_hdr = _looks_like_role_header(line) and not is_proj_mention

        if is_intern_mention:
            mode = "internship"
            if line not in separated_internships:
                separated_internships.append(line)
            internship_line_set.add(line)
        elif is_proj_mention:
            mode = "project"
            if line not in separated_projects:
                separated_projects.append(line)
            project_line_set.add(line)
        elif is_role_hdr:
            mode = "work"
            separated_work.append(line)
        elif mode == "internship":
            if line not in separated_internships:
                separated_internships.append(line)
            internship_line_set.add(line)
        elif mode == "project":
            if line not in separated_projects:
                separated_projects.append(line)
            project_line_set.add(line)
        else:
            separated_work.append(line)

    return separated_work, separated_internships, separated_projects, internship_line_set, project_line_set


def _estimate_duration_from_lines(lines: List[str]) -> Tuple[Optional[float], Optional[int]]:
    """
    Compute non-overlapping duration (years, months) from date ranges in a section's lines.
    Returns (None, None) when no reliable date intervals exist.
    """
    if not lines:
        return None, None

    intervals: List[Tuple[int, int]] = []
    now = datetime.now()
    current_ym = now.year * 12 + now.month

    for line in lines:
        for match in DATE_RANGE_REGEX.finditer(line):
            sy = int(match.group("sy"))
            sm_raw = (match.group("sm") or "").lower()
            sm = MONTH_MAP.get(sm_raw, 1)
            start_ym = sy * 12 + sm

            if match.group("present"):
                end_ym = current_ym
            else:
                ey = int(match.group("ey"))
                em_raw = (match.group("em") or "").lower()
                em = MONTH_MAP.get(em_raw, 12)
                end_ym = ey * 12 + em

            if start_ym <= end_ym <= current_ym + 12 and (end_ym - start_ym) <= 45 * 12:
                intervals.append((start_ym, end_ym))

    if intervals:
        intervals.sort()
        merged: List[Tuple[int, int]] = [intervals[0]]
        for start, end in intervals[1:]:
            prev_start, prev_end = merged[-1]
            if start <= prev_end:
                merged[-1] = (prev_start, max(prev_end, end))
            else:
                merged.append((start, end))

        total_months = sum(max(1, end - start + 1) for start, end in merged)
        return round(total_months / 12.0, 2), int(total_months)

    # Check explicit month durations (e.g. "3 months internship", "6-month internship")
    explicit_months = 0
    for line in lines:
        for m in DURATION_MONTHS_REGEX.finditer(line):
            try:
                explicit_months += int(round(float(m.group(1))))
            except ValueError:
                continue
    if explicit_months > 0:
        return round(explicit_months / 12.0, 2), explicit_months

    return None, None


def _estimate_full_time_experience(work_lines: List[str], summary_lines: List[str]) -> Tuple[Optional[float], bool]:
    """
    Estimate full-time professional work experience ONLY from non-internship work_lines
    (never counting internships or projects). Falls back to explicit years-of-experience
    mentions in work_lines/summary only if they do not mention intern/project/coursework.
    """
    years, _months = _estimate_duration_from_lines(work_lines)
    if years is not None:
        return round(years, 1), False

    safe_lines = [
        l for l in (work_lines + summary_lines)
        if not re.search(r"\b(intern|internship|project|coursework|academic|student)\b", l, re.IGNORECASE)
    ]
    if safe_lines:
        explicit = extract_years_of_experience_mentions("\n".join(safe_lines))
        if explicit is not None:
            return explicit, False

    return None, True


def _group_bullets(lines: List[str], max_items: int = 25) -> List[str]:
    items: List[str] = []
    for line in lines:
        cleaned = re.sub(r"^[•\-\*\u2022\u25cf]+\s*", "", line).strip()
        if cleaned:
            items.append(cleaned)
        if len(items) >= max_items:
            break
    return items


def _count_distinct_projects(project_lines: List[str]) -> int:
    if not project_lines:
        return 0
    # Count non-bullet header lines if there are bullets, otherwise count grouped items
    non_bullet_headers = [
        l for l in project_lines
        if not re.match(r"^[•\-\*\u2022\u25cf]\s*", l) and len(l.split()) <= 14
    ]
    if non_bullet_headers and len(non_bullet_headers) < len(project_lines):
        return len(non_bullet_headers)
    return len(_group_bullets(project_lines, max_items=15))


def parse_resume_text_structure(
    *,
    cleaned_pages: List[dict],
    cleaned_text: str,
    file_name: str = "resume.txt",
    file_type: str = "text",
    file_size_bytes: int = 0,
    content_hash: str = "",
    layout_mode: str = "single_column",
    page_count: int = 1,
) -> dict:
    """Parse already-extracted resume text/pages into structured sections, skills, education, and separate experience types."""
    sections = _split_pages_into_sections(cleaned_pages)
    by_type: Dict[str, List[str]] = {}
    all_sentence_locations: List[dict] = []
    for sec in sections:
        st = sec["section_type"]
        by_type.setdefault(st, []).extend(line for line in sec["content"].splitlines() if line.strip())
        all_sentence_locations.extend(sec["sentences"])

    header_lines = by_type.get("header", [])
    raw_name = _extract_candidate_name(header_lines, cleaned_text)
    contact = extract_masked_contact_info("\n".join(header_lines[:10]) + "\n" + cleaned_text[:1000])
    location = _extract_location(header_lines)

    skill_bundle = extract_skills_and_keywords(cleaned_text)
    all_tech = sorted(set(skill_bundle["technical_skills"] + skill_bundle["tools_and_technologies"]))

    work_lines = by_type.get("experience", [])
    internship_lines = by_type.get("internships", [])
    raw_project_lines = by_type.get("projects", [])
    separated_work, separated_internships, project_lines, internship_line_set, project_line_set = (
        _separate_work_and_internships(work_lines, internship_lines, raw_project_lines)
    )

    # Mark internship and project sentences clearly for context analyzer & evidence strength
    for sent in all_sentence_locations:
        if sent["section_type"] == "experience":
            if re.search(r"\bintern(ship)?\b", sent["text"], re.IGNORECASE) or any(
                sent["text"] in iline or iline in sent["text"] for iline in internship_line_set
            ):
                sent["section_type"] = "internships"
            elif any(sent["text"] in pline or pline in sent["text"] for pline in project_line_set):
                sent["section_type"] = "projects"

    summary_lines = by_type.get("summary", [])
    full_time_years, exp_unavailable = _estimate_full_time_experience(separated_work, summary_lines)
    internship_years, internship_months = _estimate_duration_from_lines(separated_internships)
    project_years, _proj_months = _estimate_duration_from_lines(project_lines)
    project_count = _count_distinct_projects(project_lines)

    education_lines = _group_bullets(by_type.get("education", []), max_items=12)
    edu_structured = parse_education_qualifications(
        education_lines,
        fallback_text=cleaned_text if not education_lines else "",
        is_jd=False,
    )
    edu_degrees = list(
        dict.fromkeys([q["display_name"] for q in edu_structured] + list(skill_bundle["qualifications"]))
    )

    projects = _group_bullets(project_lines, max_items=15)
    certifications = _group_bullets(by_type.get("certifications", []), max_items=15)

    warnings: List[str] = []
    if not all_tech:
        warnings.append("No recognized technical skills were explicitly detected in the resume text.")
    if not education_lines and not edu_degrees:
        warnings.append("Educational qualifications were not clearly detected in the resume.")
    if exp_unavailable:
        warnings.append("Exact years of full-time professional work experience could not be determined from date ranges.")

    structured = ResumeStructuredData(
        technical_skills=all_tech,
        categorized_skills=skill_bundle["categorized_skills"],
        soft_skills=skill_bundle["soft_skills"],
        education=education_lines,
        education_degrees=edu_degrees,
        education_structured=edu_structured,
        work_experience=_group_bullets(separated_work, max_items=25),
        internships=_group_bullets(separated_internships, max_items=12),
        projects=projects,
        certifications=certifications,
        total_experience_years=full_time_years,
        full_time_experience_years=full_time_years,
        internship_experience_years=round(internship_years, 2) if internship_years is not None else None,
        internship_months=internship_months,
        project_experience_years=round(project_years, 2) if project_years is not None else None,
        project_count=project_count,
        relevant_experience_years=full_time_years,
        experience_evidence_unavailable=exp_unavailable,
        extraction_warnings=warnings,
        sections_detected=list(dict.fromkeys(sec["section_type"] for sec in sections)),
        layout_mode=layout_mode,
    )

    redacted_text = redact_pii_from_text(cleaned_text)

    return {
        "file_name": file_name,
        "file_type": file_type,
        "file_size_bytes": file_size_bytes,
        "content_hash": content_hash,
        "candidate_name": mask_candidate_name(raw_name),
        "contact_email_masked": contact["email_masked"],
        "contact_phone_detected": contact["phone_detected"],
        "contact_location": location,
        "contact_links": contact["links"],
        "raw_text": cleaned_text,
        "raw_text_redacted": redacted_text,
        "structured_data": structured.model_dump(),
        "sections": sections,
        "sentence_locations": all_sentence_locations,
        "extraction_metadata": {
            "page_count": page_count,
            "layout_mode": layout_mode,
            "keybert_used": skill_bundle["keybert_used"],
            "spacy_full_model_used": skill_bundle["spacy_full_model_used"],
        },
        "taxonomy_hits": skill_bundle["taxonomy_hits"],
        "domain_keywords": skill_bundle["domain_keywords"],
    }


def parse_resume_file(filename: str, file_bytes: bytes, max_size_bytes: int) -> dict:
    """Validate and extract structured resume data from an uploaded PDF or DOCX file."""
    safe_name = sanitize_filename(filename)
    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if ext not in {"pdf", "docx"}:
        raise ResumeValidationError("Unsupported file format. Please upload a PDF (.pdf) or Word (.docx) resume.")

    if not file_bytes:
        raise ResumeValidationError("Uploaded file is empty.")

    if len(file_bytes) > max_size_bytes:
        max_mb = round(max_size_bytes / (1024 * 1024), 1)
        raise ResumeValidationError(f"File exceeds the maximum allowed size of {max_mb} MB.")

    try:
        doc_bundle = extract_pdf_with_layout(file_bytes) if ext == "pdf" else extract_docx_structured(file_bytes)
    except (PDFExtractionError, DOCXExtractionError) as exc:
        raise ResumeValidationError(str(exc)) from exc

    cleaned_text = clean_text(doc_bundle["full_text"])
    if len(cleaned_text) < 40:
        raise ResumeValidationError(
            "No readable text could be extracted from this document. "
            "If it is a scanned image PDF, please upload a text-based PDF or DOCX file."
        )

    cleaned_pages = [
        {
            "page_number": p["page_number"],
            "text": clean_text(p["text"]),
            "is_multi_column": p.get("is_multi_column", False),
        }
        for p in doc_bundle.get("pages", [])
        if clean_text(p.get("text", ""))
    ]
    if not cleaned_pages:
        cleaned_pages = [{"page_number": 1, "text": cleaned_text, "is_multi_column": False}]

    return parse_resume_text_structure(
        cleaned_pages=cleaned_pages,
        cleaned_text=cleaned_text,
        file_name=safe_name,
        file_type=ext,
        file_size_bytes=len(file_bytes),
        content_hash=hashlib.sha256(file_bytes).hexdigest(),
        layout_mode=doc_bundle.get("layout_mode", "single_column"),
        page_count=doc_bundle.get("page_count", 1),
    )
