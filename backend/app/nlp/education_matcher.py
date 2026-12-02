"""Structured education qualification extraction, normalization, and compatibility matching."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


LEVEL_RANK = {
    "diploma": 1,
    "associate": 2,
    "bachelor": 3,
    "master": 4,
    "doctorate": 5,
}

LEVEL_LABELS = {
    "diploma": "Diploma / Certificate",
    "associate": "Associate's Degree",
    "bachelor": "Bachelor's Degree",
    "master": "Master's Degree",
    "doctorate": "Doctoral Degree (PhD)",
}


@dataclass(frozen=True)
class DegreeSpec:
    canonical_id: str
    full_name: str
    abbreviation: str
    level: str  # diploma | associate | bachelor | master | doctorate
    default_discipline: Optional[str]
    related_classifications: Tuple[str, ...]
    aliases: Tuple[str, ...]
    case_sensitive_aliases: Tuple[str, ...] = ()
    is_generic: bool = False


DEGREE_CATALOG: Tuple[DegreeSpec, ...] = (
    DegreeSpec(
        canonical_id="bca",
        full_name="Bachelor of Computer Applications",
        abbreviation="BCA",
        level="bachelor",
        default_discipline="Computer Applications",
        related_classifications=(
            "Bachelor's Degree",
            "Computer Science",
            "Information Technology",
            "Software Engineering",
            "BSc Computer Science",
        ),
        aliases=(
            "bachelor of computer applications",
            "bachelor in computer applications",
            "bachelor of computer application",
            "b.c.a.",
            "b.c.a",
            "bca",
        ),
    ),
    DegreeSpec(
        canonical_id="mca",
        full_name="Master of Computer Applications",
        abbreviation="MCA",
        level="master",
        default_discipline="Computer Applications",
        related_classifications=(
            "Master's Degree",
            "Computer Science",
            "Information Technology",
            "Software Engineering",
            "MSc Computer Science",
        ),
        aliases=(
            "master of computer applications",
            "master in computer applications",
            "master of computer application",
            "m.c.a.",
            "m.c.a",
            "mca",
        ),
    ),
    DegreeSpec(
        canonical_id="btech",
        full_name="Bachelor of Technology",
        abbreviation="BTech",
        level="bachelor",
        default_discipline="Engineering / Technology",
        related_classifications=(
            "Bachelor's Degree",
            "Bachelor of Engineering",
            "Computer Science",
            "Information Technology",
            "Software Engineering",
        ),
        aliases=(
            "bachelor of technology",
            "bachelor in technology",
            "b.tech.",
            "b.tech",
            "b tech",
            "btech",
        ),
    ),
    DegreeSpec(
        canonical_id="be",
        full_name="Bachelor of Engineering",
        abbreviation="BE",
        level="bachelor",
        default_discipline="Engineering",
        related_classifications=(
            "Bachelor's Degree",
            "Bachelor of Technology",
            "Computer Science",
            "Information Technology",
            "Software Engineering",
        ),
        aliases=(
            "bachelor of engineering",
            "bachelor in engineering",
            "b.e.",
            "b.e",
        ),
        case_sensitive_aliases=("BE", "B.E", "B.E."),
    ),
    DegreeSpec(
        canonical_id="bsc",
        full_name="Bachelor of Science",
        abbreviation="BSc",
        level="bachelor",
        default_discipline="Science",
        related_classifications=(
            "Bachelor's Degree",
            "Computer Science",
            "Information Technology",
            "Data Science",
            "Mathematics / Statistics",
        ),
        aliases=(
            "bachelor of science",
            "bachelor in science",
            "b.sc.",
            "b.sc",
            "b sc",
            "bsc",
            "b.s.",
            "b.s",
        ),
        case_sensitive_aliases=("BS", "B.S", "B.S.", "BSc", "B.Sc", "B.Sc."),
    ),
    DegreeSpec(
        canonical_id="ba",
        full_name="Bachelor of Arts",
        abbreviation="BA",
        level="bachelor",
        default_discipline="Arts / Humanities",
        related_classifications=("Bachelor's Degree",),
        aliases=("bachelor of arts", "b.a.", "b.a"),
        case_sensitive_aliases=("BA", "B.A", "B.A."),
    ),
    DegreeSpec(
        canonical_id="bba",
        full_name="Bachelor of Business Administration",
        abbreviation="BBA",
        level="bachelor",
        default_discipline="Business Administration",
        related_classifications=("Bachelor's Degree", "Management"),
        aliases=("bachelor of business administration", "b.b.a.", "b.b.a", "bba"),
    ),
    DegreeSpec(
        canonical_id="bcom",
        full_name="Bachelor of Commerce",
        abbreviation="BCom",
        level="bachelor",
        default_discipline="Commerce",
        related_classifications=("Bachelor's Degree", "Business Administration"),
        aliases=("bachelor of commerce", "b.com.", "b.com", "bcom"),
    ),
    DegreeSpec(
        canonical_id="mtech",
        full_name="Master of Technology",
        abbreviation="MTech",
        level="master",
        default_discipline="Engineering / Technology",
        related_classifications=(
            "Master's Degree",
            "Master of Engineering",
            "Computer Science",
            "Software Engineering",
        ),
        aliases=(
            "master of technology",
            "master in technology",
            "m.tech.",
            "m.tech",
            "m tech",
            "mtech",
        ),
    ),
    DegreeSpec(
        canonical_id="me",
        full_name="Master of Engineering",
        abbreviation="ME",
        level="master",
        default_discipline="Engineering",
        related_classifications=(
            "Master's Degree",
            "Master of Technology",
            "Computer Science",
            "Software Engineering",
        ),
        aliases=("master of engineering", "master in engineering", "m.e.", "m.e"),
        case_sensitive_aliases=("ME", "M.E", "M.E."),
    ),
    DegreeSpec(
        canonical_id="msc",
        full_name="Master of Science",
        abbreviation="MSc",
        level="master",
        default_discipline="Science",
        related_classifications=(
            "Master's Degree",
            "Computer Science",
            "Data Science",
            "Information Technology",
        ),
        aliases=(
            "master of science",
            "master in science",
            "m.sc.",
            "m.sc",
            "m sc",
            "msc",
            "m.s.",
            "m.s",
        ),
        case_sensitive_aliases=("MS", "M.S", "M.S.", "MSc", "M.Sc", "M.Sc."),
    ),
    DegreeSpec(
        canonical_id="mba",
        full_name="Master of Business Administration",
        abbreviation="MBA",
        level="master",
        default_discipline="Business Administration",
        related_classifications=("Master's Degree", "Management"),
        aliases=("master of business administration", "m.b.a.", "m.b.a", "mba"),
    ),
    DegreeSpec(
        canonical_id="phd",
        full_name="Doctor of Philosophy",
        abbreviation="PhD",
        level="doctorate",
        default_discipline=None,
        related_classifications=("Doctoral Degree (PhD)", "Research"),
        aliases=("doctor of philosophy", "doctoral degree", "doctorate", "ph.d.", "ph.d", "phd"),
    ),
    DegreeSpec(
        canonical_id="associate",
        full_name="Associate's Degree",
        abbreviation="Associate",
        level="associate",
        default_discipline=None,
        related_classifications=("Associate's Degree",),
        aliases=(
            "associate's degree",
            "associates degree",
            "associate degree",
            "associate of science",
            "associate of arts",
            "a.s.",
            "a.a.",
        ),
    ),
    DegreeSpec(
        canonical_id="diploma",
        full_name="Diploma",
        abbreviation="Diploma",
        level="diploma",
        default_discipline=None,
        related_classifications=("Diploma", "Polytechnic Diploma"),
        aliases=(
            "polytechnic diploma",
            "post graduate diploma",
            "pg diploma",
            "diploma",
        ),
    ),
    # Generic level-only degree specifications (checked after specific degrees)
    DegreeSpec(
        canonical_id="generic_bachelor",
        full_name="Bachelor's Degree",
        abbreviation="Bachelor's",
        level="bachelor",
        default_discipline=None,
        related_classifications=("BCA", "BSc", "BTech", "BE", "BA", "BBA", "BCom"),
        aliases=(
            "bachelor's degree",
            "bachelors degree",
            "bachelor degree",
            "bachelor's",
            "bachelors",
            "undergraduate degree",
            "4-year degree",
            "four-year degree",
        ),
        is_generic=True,
    ),
    DegreeSpec(
        canonical_id="generic_master",
        full_name="Master's Degree",
        abbreviation="Master's",
        level="master",
        default_discipline=None,
        related_classifications=("MCA", "MSc", "MTech", "ME", "MBA"),
        aliases=(
            "master's degree",
            "masters degree",
            "master degree",
            "master's",
            "masters",
            "graduate degree",
            "postgraduate degree",
        ),
        is_generic=True,
    ),
)


DISCIPLINE_PATTERNS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("Computer Science", ("computer science and engineering", "computer science", "cse", "cs")),
    ("Computer Applications", ("computer applications", "computer application")),
    ("Information Technology", ("information technology", "information systems", "it")),
    ("Software Engineering", ("software engineering",)),
    ("Data Science", ("data science", "data analytics")),
    ("Artificial Intelligence", ("artificial intelligence", "machine learning", "ai & ml", "ai/ml")),
    ("Computer Engineering", ("computer engineering",)),
    ("Electronics / Electrical", ("electronics", "electrical engineering", "ece", "eee")),
    ("Mathematics / Statistics", ("mathematics", "applied mathematics", "statistics", "math")),
    ("Engineering / Technology", ("engineering", "technology")),
    ("Business Administration", ("business administration", "management")),
)

RELATED_DISCIPLINES: Dict[str, set[str]] = {
    "Computer Applications": {
        "Computer Science",
        "Information Technology",
        "Software Engineering",
        "Computer Engineering",
        "Data Science",
        "Engineering / Technology",
    },
    "Computer Science": {
        "Computer Applications",
        "Information Technology",
        "Software Engineering",
        "Computer Engineering",
        "Data Science",
        "Artificial Intelligence",
        "Engineering / Technology",
    },
    "Information Technology": {
        "Computer Science",
        "Computer Applications",
        "Software Engineering",
        "Computer Engineering",
        "Engineering / Technology",
    },
    "Software Engineering": {
        "Computer Science",
        "Computer Applications",
        "Information Technology",
        "Computer Engineering",
        "Engineering / Technology",
    },
    "Computer Engineering": {
        "Computer Science",
        "Computer Applications",
        "Information Technology",
        "Software Engineering",
        "Engineering / Technology",
    },
    "Data Science": {
        "Computer Science",
        "Artificial Intelligence",
        "Mathematics / Statistics",
        "Computer Applications",
    },
    "Artificial Intelligence": {
        "Computer Science",
        "Data Science",
        "Software Engineering",
    },
    "Mathematics / Statistics": {
        "Data Science",
        "Computer Science",
    },
    "Engineering / Technology": {
        "Computer Science",
        "Information Technology",
        "Software Engineering",
        "Computer Engineering",
        "Computer Applications",
    },
}

MANDATORY_DEGREE_CUES = re.compile(
    r"\b(mandatory|strictly|must\s+(?:have|hold|possess)|only|required\s+degree|specifically)\b",
    re.IGNORECASE,
)

OR_RELATED_CUES = re.compile(
    r"\b(or\s+related|or\s+equivalent|or\s+similar|related\s+field|equivalent\s+field)\b",
    re.IGNORECASE,
)


def _normalize_quotes(text: str) -> str:
    return (text or "").replace("’", "'").replace("‘", "'").replace("`", "'")


def _compile_edu_pattern(term: str, case_sensitive: bool = False) -> re.Pattern[str]:
    escaped = re.escape(term)
    pattern = rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern, flags)


def _extract_discipline(text: str, default_discipline: Optional[str]) -> Optional[str]:
    norm = _normalize_quotes(text)
    for discipline, aliases in DISCIPLINE_PATTERNS:
        for alias in aliases:
            # Guard short codes like "cs", "it", "ai" so they don't match ordinary words
            if len(alias) <= 3:
                if re.search(rf"(?<![A-Za-z0-9_]){re.escape(alias.upper())}(?![A-Za-z0-9_])", norm):
                    return discipline
                if re.search(rf"\b(?:in|of)\s+{re.escape(alias)}\b", norm, re.IGNORECASE):
                    return discipline
            else:
                if _compile_edu_pattern(alias, case_sensitive=False).search(norm):
                    return discipline
    return default_discipline


def _match_degree_specs(clause: str) -> List[DegreeSpec]:
    norm = _normalize_quotes(clause)
    matched_specs: List[DegreeSpec] = []
    seen_ids: set[str] = set()

    # Check specific degrees first, then generic ones only if no specific degree matched in same span
    specific_specs = [s for s in DEGREE_CATALOG if not s.is_generic]
    generic_specs = [s for s in DEGREE_CATALOG if s.is_generic]

    for spec in specific_specs:
        hit = False
        for alias in spec.aliases:
            if _compile_edu_pattern(alias, case_sensitive=False).search(norm):
                hit = True
                break
        if not hit:
            for cs_alias in spec.case_sensitive_aliases:
                if _compile_edu_pattern(cs_alias, case_sensitive=True).search(norm):
                    hit = True
                    break
        if hit and spec.canonical_id not in seen_ids:
            seen_ids.add(spec.canonical_id)
            matched_specs.append(spec)

    if not matched_specs:
        for spec in generic_specs:
            for alias in spec.aliases:
                if _compile_edu_pattern(alias, case_sensitive=False).search(norm):
                    if spec.canonical_id not in seen_ids:
                        seen_ids.add(spec.canonical_id)
                        matched_specs.append(spec)
                    break

    return matched_specs


def parse_education_qualifications(
    lines: List[str],
    fallback_text: str = "",
    *,
    is_jd: bool = False,
    importance_override: Optional[str] = None,
) -> List[dict]:
    """
    Parse structured education qualifications from resume education lines or JD lines.
    Each record stores:
      - full_name, abbreviation, qualification_level, level_rank, level_label
      - academic_discipline, related_classifications
      - is_generic, is_mandatory_specific, accepts_related_field, importance_level, raw_text
    """
    source_lines = [line.strip() for line in lines if line and line.strip()]
    if not source_lines and fallback_text:
        source_lines = [line.strip() for line in fallback_text.splitlines() if line.strip()]

    extracted: List[dict] = []
    seen_keys: set[Tuple[str, Optional[str], str]] = set()

    for line in source_lines:
        norm_line = _normalize_quotes(line)
        specs = _match_degree_specs(norm_line)
        if not specs:
            continue

        is_mandatory_specific = bool(MANDATORY_DEGREE_CUES.search(norm_line)) if is_jd else False
        accepts_related = bool(OR_RELATED_CUES.search(norm_line)) if is_jd else False

        imp = importance_override or ("mandatory" if is_jd else "general")
        if is_jd and importance_override is None:
            if re.search(r"\b(preferred|nice to have|bonus|optional|plus)\b", norm_line, re.IGNORECASE):
                imp = "preferred"
            else:
                imp = "mandatory"

        for spec in specs:
            discipline = _extract_discipline(norm_line, spec.default_discipline)
            # If generic "Bachelor's degree" has no discipline, keep discipline=None
            if spec.is_generic and discipline == spec.default_discipline:
                discipline = _extract_discipline(norm_line, None)

            # Avoid tagging e.g. "Mandatory BTech" as generic if specific degree was found
            key = (spec.canonical_id, discipline, imp)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            related_list = list(spec.related_classifications)
            if discipline and discipline in RELATED_DISCIPLINES:
                for rd in sorted(RELATED_DISCIPLINES[discipline]):
                    if rd not in related_list:
                        related_list.append(rd)

            display_name = (
                f"{spec.abbreviation} in {discipline}"
                if discipline and discipline not in spec.full_name and not (spec.abbreviation == "BCA" and discipline == "Computer Applications") and not (spec.abbreviation == "MCA" and discipline == "Computer Applications")
                else (spec.full_name if spec.is_generic else f"{spec.full_name} ({spec.abbreviation})")
            )

            extracted.append(
                {
                    "canonical_id": spec.canonical_id,
                    "full_name": spec.full_name,
                    "abbreviation": spec.abbreviation,
                    "display_name": display_name,
                    "qualification_level": spec.level,
                    "level_rank": LEVEL_RANK[spec.level],
                    "level_label": LEVEL_LABELS[spec.level],
                    "academic_discipline": discipline,
                    "related_classifications": related_list,
                    "is_generic": spec.is_generic,
                    "is_mandatory_specific": is_mandatory_specific and not spec.is_generic,
                    "accepts_related_field": accepts_related,
                    "importance_level": imp,
                    "raw_text": line[:220],
                }
            )

    return extracted


def _disciplines_related(d1: Optional[str], d2: Optional[str]) -> str:
    """Return 'exact' | 'related' | 'unspecified' | 'different'."""
    if not d2:
        return "unspecified"
    if not d1:
        return "unspecified"
    if d1.lower() == d2.lower():
        return "exact"
    if d2 in RELATED_DISCIPLINES.get(d1, set()) or d1 in RELATED_DISCIPLINES.get(d2, set()):
        return "related"
    return "different"


def compare_single_qualification(cand: dict, req: dict) -> dict:
    """
    Compare a single candidate qualification against a single JD requirement qualification.

    Implements the structured rules:
      - BCA vs Bachelor's degree -> Equivalent
      - BCA vs Bachelor of Computer Applications -> Exact match
      - BCA vs Bachelor's in Computer Science -> Related; evaluate discipline
      - BCA vs Mandatory BTech in Computer Science -> Not automatically equivalent
      - MCA vs Master's degree -> Equivalent
      - Diploma vs Bachelor's degree -> Not equivalent
    """
    cand_rank = int(cand["level_rank"])
    req_rank = int(req["level_rank"])
    cand_disc = cand.get("academic_discipline")
    req_disc = req.get("academic_discipline")
    disc_rel = _disciplines_related(cand_disc, req_disc)

    # 1. Qualification level check first (do not confuse level with specialization)
    if cand_rank < req_rank:
        return {
            "status": "Not equivalent",
            "level_compatibility": f"Insufficient ({cand['level_label']} < required {req['level_label']})",
            "specialization_compatibility": "Not evaluated (level below requirement)",
            "credit": 0.0,
            "explanation": (
                f"Resume shows {cand['display_name']} ({cand['level_label']}), which is below the "
                f"required {req['level_label']} level ({req['display_name']})."
            ),
        }

    # 2. JD specifies a mandatory specific degree classification (e.g., Mandatory BTech in Computer Science)
    if req.get("is_mandatory_specific") and cand["canonical_id"] != req["canonical_id"]:
        # Allow BTech <-> BE equivalence? Prompt explicitly tests BCA vs Mandatory BTech -> Not automatically equivalent.
        return {
            "status": "Not automatically equivalent",
            "level_compatibility": f"Meets level ({cand['level_label']})",
            "specialization_compatibility": (
                f"Specific degree '{req['abbreviation']}' mandated; candidate holds '{cand['abbreviation']}'"
                + (f" ({cand_disc} vs {req_disc})" if cand_disc and req_disc else "")
            ),
            "credit": 0.45,
            "explanation": (
                f"JD explicitly mandates {req['full_name']} ({req['abbreviation']}). "
                f"Candidate holds {cand['full_name']} ({cand['abbreviation']}), which meets the {req['level_label']} level "
                f"but is not automatically equivalent to a mandatory {req['abbreviation']} requirement."
            ),
        }

    # 3. Exact degree type match (e.g. BCA vs Bachelor of Computer Applications)
    if cand["canonical_id"] == req["canonical_id"]:
        if disc_rel in {"exact", "unspecified"}:
            return {
                "status": "Exact match",
                "level_compatibility": f"Exact level ({cand['level_label']})",
                "specialization_compatibility": f"Exact specialization ({cand_disc or 'General'})",
                "credit": 1.0,
                "explanation": (
                    f"Exact match: {cand['full_name']} ({cand['abbreviation']}) directly satisfies "
                    f"{req['full_name']} ({req['abbreviation']})."
                ),
            }
        if disc_rel == "related":
            return {
                "status": "Related; evaluate discipline",
                "level_compatibility": f"Exact level ({cand['level_label']})",
                "specialization_compatibility": f"Related discipline ({cand_disc} ↔ {req_disc})",
                "credit": 0.85,
                "explanation": (
                    f"Same degree classification ({cand['abbreviation']}), with related discipline: "
                    f"{cand_disc} vs required {req_disc}."
                ),
            }
        return {
            "status": "Related; evaluate discipline",
            "level_compatibility": f"Exact level ({cand['level_label']})",
            "specialization_compatibility": f"Different discipline ({cand_disc} vs {req_disc})",
            "credit": 0.6,
            "explanation": (
                f"Degree level and type match ({cand['abbreviation']}), but specialization differs "
                f"({cand_disc} vs required {req_disc}); evaluate discipline relevance."
            ),
        }

    # 4. Generic level requirement (e.g., BCA vs Bachelor's degree, MCA vs Master's degree)
    if req.get("is_generic") and not req_disc:
        return {
            "status": "Equivalent",
            "level_compatibility": f"Equivalent ({cand['level_label']} satisfies {req['level_label']})",
            "specialization_compatibility": f"Any specialization accepted ({cand_disc or 'Detected'})",
            "credit": 1.0,
            "explanation": (
                f"{cand['full_name']} ({cand['abbreviation']}) is a recognized {cand['level_label']} "
                f"and satisfies the generic {req['full_name']} requirement."
            ),
        }

    # 5. Generic degree with specific discipline (e.g., BCA vs Bachelor's in Computer Science)
    if req.get("is_generic") and req_disc:
        if disc_rel == "exact":
            return {
                "status": "Equivalent",
                "level_compatibility": f"Equivalent ({cand['level_label']} satisfies {req['level_label']})",
                "specialization_compatibility": f"Exact discipline ({cand_disc})",
                "credit": 1.0,
                "explanation": (
                    f"{cand['display_name']} meets the {req['level_label']} level and matches "
                    f"the required {req_disc} specialization."
                ),
            }
        if disc_rel == "related":
            return {
                "status": "Related; evaluate discipline",
                "level_compatibility": f"Equivalent ({cand['level_label']} satisfies {req['level_label']})",
                "specialization_compatibility": f"Related discipline ({cand_disc} ↔ {req_disc})",
                "credit": 0.85,
                "explanation": (
                    f"{cand['full_name']} ({cand['abbreviation']}) satisfies the {req['level_label']} level, "
                    f"and its discipline ({cand_disc}) is related to {req_disc}; evaluate discipline alignment."
                ),
            }
        return {
            "status": "Related; evaluate discipline",
            "level_compatibility": f"Equivalent ({cand['level_label']} satisfies {req['level_label']})",
            "specialization_compatibility": f"Different discipline ({cand_disc or 'Unspecified'} vs {req_disc})",
            "credit": 0.55,
            "explanation": (
                f"{cand['full_name']} ({cand['abbreviation']}) meets the {req['level_label']} level, "
                f"but the specialization ({cand_disc or 'unspecified'}) differs from {req_disc}."
            ),
        }

    # 6. Different specific degrees at >= level (e.g., BSc CS vs BTech CS, or BCA vs BTech CS non-mandatory)
    if disc_rel in {"exact", "related"}:
        return {
            "status": "Related; evaluate discipline",
            "level_compatibility": f"Equivalent ({cand['level_label']} meets {req['level_label']})",
            "specialization_compatibility": (
                f"Exact discipline ({cand_disc})" if disc_rel == "exact" else f"Related discipline ({cand_disc} ↔ {req_disc})"
            ),
            "credit": 0.85 if disc_rel == "exact" else 0.78,
            "explanation": (
                f"{cand['full_name']} ({cand['abbreviation']}) meets the {req['level_label']} level with "
                f"{'matching' if disc_rel == 'exact' else 'related'} specialization, though the degree title differs from {req['abbreviation']}."
            ),
        }

    return {
        "status": "Related; evaluate discipline",
        "level_compatibility": f"Meets level ({cand['level_label']})",
        "specialization_compatibility": f"Different specialization ({cand_disc or 'Unspecified'} vs {req_disc or 'General'})",
        "credit": 0.55,
        "explanation": (
            f"{cand['full_name']} ({cand['abbreviation']}) satisfies the {req['level_label']} level, "
            f"but differs in degree classification/discipline from {req['display_name']}."
        ),
    }


def evaluate_education_requirements(
    resume_quals: List[dict],
    jd_quals: List[dict],
) -> dict:
    """
    Evaluate all JD education requirements against structured resume qualifications.
    Returns transparent level compatibility, specialization compatibility, per-requirement
    decisions, overall education score (0..100), status, and explanation summary.
    """
    if not jd_quals:
        has_cand = bool(resume_quals)
        return {
            "score": 100.0 if has_cand else 80.0,
            "status": "not_specified_in_jd",
            "qualification_level_compatibility": "Not specified in JD",
            "specialization_compatibility": "Not specified in JD",
            "matched_qualifications": [q["display_name"] for q in resume_quals],
            "missing_qualifications": [],
            "requirement_evaluations": [],
            "summary": (
                "No specific academic degree requirement was detected in the job description."
                + (f" Resume lists: {', '.join(q['display_name'] for q in resume_quals)}." if has_cand else "")
            ),
        }

    if not resume_quals:
        return {
            "score": 0.0,
            "status": "unavailable_in_resume",
            "qualification_level_compatibility": "Not found in uploaded resume",
            "specialization_compatibility": "Not found in uploaded resume",
            "matched_qualifications": [],
            "missing_qualifications": [q["display_name"] for q in jd_quals],
            "requirement_evaluations": [
                {
                    "jd_requirement": q["display_name"],
                    "jd_level": q["level_label"],
                    "jd_discipline": q.get("academic_discipline") or "Any",
                    "resume_qualification": "Not found in uploaded resume",
                    "status": "Not found",
                    "level_compatibility": "Not found in uploaded resume",
                    "specialization_compatibility": "Not found in uploaded resume",
                    "credit": 0.0,
                    "importance_level": q.get("importance_level", "mandatory"),
                    "explanation": (
                        f"'{q['display_name']}' was not detected in the uploaded resume. "
                        "This indicates absence of detected evidence, not definitive lack of qualification."
                    ),
                }
                for q in jd_quals
            ],
            "summary": (
                "Job description specifies educational requirements, but no degree or qualification "
                "was detected in the uploaded resume."
            ),
        }

    # For each JD qualification, pick the candidate qualification yielding the highest credit
    evaluations: List[dict] = []
    matched_labels: List[str] = []
    missing_labels: List[str] = []

    total_weight = 0.0
    earned_weight = 0.0

    for req in jd_quals:
        best_cmp = None
        best_cand = None
        for cand in resume_quals:
            cmp_res = compare_single_qualification(cand, req)
            if best_cmp is None or cmp_res["credit"] > best_cmp["credit"]:
                best_cmp = cmp_res
                best_cand = cand

        assert best_cmp is not None and best_cand is not None
        imp = req.get("importance_level", "mandatory")
        w = 2.0 if imp == "mandatory" else 1.0
        total_weight += w
        earned_weight += w * best_cmp["credit"]

        evaluations.append(
            {
                "jd_requirement": req["display_name"],
                "jd_level": req["level_label"],
                "jd_discipline": req.get("academic_discipline") or "Any / General",
                "resume_qualification": best_cand["display_name"],
                "resume_level": best_cand["level_label"],
                "resume_discipline": best_cand.get("academic_discipline") or "General",
                "status": best_cmp["status"],
                "level_compatibility": best_cmp["level_compatibility"],
                "specialization_compatibility": best_cmp["specialization_compatibility"],
                "credit": best_cmp["credit"],
                "importance_level": imp,
                "explanation": best_cmp["explanation"],
            }
        )

        if best_cmp["credit"] >= 0.75:
            matched_labels.append(f"{req['display_name']} ({best_cmp['status']})")
        elif best_cmp["credit"] > 0.0:
            missing_labels.append(f"{req['display_name']} ({best_cmp['status']})")
        else:
            missing_labels.append(f"{req['display_name']} ({best_cmp['status']})")

    score = round((earned_weight / total_weight) * 100.0, 2) if total_weight > 0 else 0.0

    # Overall level & specialization compatibility summary from the highest-priority (mandatory first) evaluation
    primary_eval = next((e for e in evaluations if e["importance_level"] == "mandatory"), evaluations[0])
    all_full = all(e["credit"] >= 0.85 for e in evaluations)
    any_credit = any(e["credit"] > 0.0 for e in evaluations)

    if all_full:
        overall_status = "meets_requirement"
    elif any_credit:
        overall_status = "partial_match"
    else:
        overall_status = "missing_requirement"

    return {
        "score": score,
        "status": overall_status,
        "qualification_level_compatibility": primary_eval["level_compatibility"],
        "specialization_compatibility": primary_eval["specialization_compatibility"],
        "matched_qualifications": matched_labels,
        "missing_qualifications": missing_labels,
        "requirement_evaluations": evaluations,
        "summary": " ".join(dict.fromkeys(e["explanation"] for e in evaluations[:3])),
    }
