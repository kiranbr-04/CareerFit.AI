"""Transparent 5-category weighted compatibility scoring engine."""

from __future__ import annotations

from typing import Dict, List, Optional

from app.config import get_settings
from app.database.schemas import (
    EducationComparison,
    EducationRequirementEvaluation,
    ExperienceComparison,
    MatchedKeywordItem,
    MissingKeywordItem,
    RequirementMatchDetail,
    ScoreBreakdown,
    ScoreComponentDetail,
    ScoringWeightsInput,
    UnmetRequirements,
)
from app.nlp.education_matcher import evaluate_education_requirements, parse_education_qualifications


def _resolve_weights(custom_weights: Optional[ScoringWeightsInput]) -> Dict[str, float]:
    base = get_settings().normalized_weights()
    if not custom_weights:
        return base

    overrides = custom_weights.model_dump(exclude_none=True)
    # Map any legacy weight keys cleanly if supplied
    mapped: Dict[str, float] = {}
    for k in ("technical_skills", "tools_and_technologies", "education", "experience", "other_requirements"):
        if k in overrides:
            mapped[k] = overrides[k]

    if "required_qualifications" in overrides and "education" not in mapped:
        mapped["education"] = overrides["required_qualifications"]
    if "responsibilities" in overrides and "other_requirements" not in mapped:
        mapped["other_requirements"] = overrides["responsibilities"]

    merged = {**base, **mapped}
    total = sum(max(0.0, v) for v in merged.values())
    if total <= 0:
        return base
    return {k: round(max(0.0, v) / total, 4) for k, v in merged.items()}


def _level_weight(level: str) -> float:
    if level == "mandatory":
        return 2.0
    if level == "preferred":
        return 1.0
    return 1.5


def _evidence_multiplier(ev_class: str) -> float:
    if ev_class == "Negated mention":
        return 0.0
    if ev_class == "Learning or interest":
        return 0.25
    if ev_class == "Unclear evidence":
        return 0.40
    if ev_class == "Skills-section mention":
        return 0.45
    if ev_class == "Demonstrated project experience":
        return 0.75
    if ev_class == "Demonstrated internship experience":
        return 0.80
    return 1.0  # Demonstrated professional experience


def _compute_weighted_skill_bucket_score(
    matched_items: List[MatchedKeywordItem],
    missing_items: List[MissingKeywordItem],
    *,
    is_tools_bucket: bool,
) -> float:
    """
    Compute evidence-weighted and mandatory-weighted score for either:
      - Core technical skills (programming languages, frameworks/libraries, databases, ML/AI concepts)
      - Tools and technologies (development tools, cloud technologies)
    Skills-section-only mentions receive reduced credit (0.45x) compared to project/work evidence.
    """
    def _in_bucket(category: str, subcategory: str) -> bool:
        if is_tools_bucket:
            return category == "tool_technology" or subcategory in {"development_tool", "cloud_technology"}
        return category == "technical_skill" and subcategory not in {"development_tool", "cloud_technology"}

    matched_sub = [m for m in matched_items if _in_bucket(m.category, m.subcategory)]
    missing_sub = [m for m in missing_items if _in_bucket(m.category, m.subcategory)]

    if not matched_sub and not missing_sub:
        return 100.0

    matched_weight = sum(
        _level_weight(m.requirement_level) * _evidence_multiplier(m.evidence_classification)
        for m in matched_sub
    )
    # Related skills (e.g. Flask when FastAPI is required) receive small partial credit (0.35), never full
    related_credit = sum(
        _level_weight(m.requirement_level) * 0.35
        for m in missing_sub
        if m.match_classification == "Related skill" and not m.negated_in_resume
    )
    total_weight = sum(_level_weight(m.requirement_level) for m in matched_sub) + sum(
        _level_weight(m.requirement_level) for m in missing_sub
    )
    return round(min(100.0, ((matched_weight + related_credit) / total_weight) * 100.0), 2) if total_weight > 0 else 0.0


def _requirement_match_credit(match_class: str) -> float:
    if match_class == "Exact match":
        return 1.0
    if match_class == "Equivalent skill":
        return 0.95
    if match_class == "Related skill":
        return 0.55
    if match_class == "Mentioned but insufficient evidence":
        return 0.40
    if match_class == "Uncertain":
        return 0.30
    return 0.0


def _compute_requirement_bucket_score(
    requirement_matches: List[RequirementMatchDetail],
    importance: Optional[str] = None,
    categories: Optional[set[str]] = None,
    fallback: float = 100.0,
) -> float:
    subset = [
        rm
        for rm in requirement_matches
        if (importance is None or rm.importance_level == importance)
        and (categories is None or rm.requirement_category in categories)
    ]
    if not subset:
        return fallback
    weighted_earned = sum(_level_weight(rm.importance_level) * _requirement_match_credit(rm.match_classification) for rm in subset)
    total_weight = sum(_level_weight(rm.importance_level) for rm in subset)
    return round((weighted_earned / total_weight) * 100.0, 2) if total_weight > 0 else fallback


def _evaluate_experience(
    parsed_resume: dict,
    parsed_jd: dict,
    requirement_matches: List[RequirementMatchDetail],
) -> tuple[float, ExperienceComparison]:
    """
    Compare JD required years against full-time professional experience.
    Internships and projects are extracted and displayed separately;
    projects are NEVER automatically counted as professional work experience.
    """
    res_data = parsed_resume["structured_data"]
    jd_data = parsed_jd["structured_data"]

    req_years: Optional[float] = jd_data.get("required_experience_years")
    pref_years: Optional[float] = jd_data.get("preferred_experience_years")
    full_time_years: Optional[float] = res_data.get("full_time_experience_years")
    if full_time_years is None:
        full_time_years = res_data.get("total_experience_years")
    internship_years: Optional[float] = res_data.get("internship_experience_years")
    internship_months: Optional[int] = res_data.get("internship_months")
    project_years: Optional[float] = res_data.get("project_experience_years")
    project_count: int = int(res_data.get("project_count") or len(res_data.get("projects", [])))

    work_entries: List[str] = res_data.get("work_experience", [])
    internship_entries: List[str] = res_data.get("internships", [])
    project_entries: List[str] = res_data.get("projects", [])

    jd_skills = {s.lower() for s in jd_data.get("required_technical_skills", []) + jd_data.get("preferred_skills", [])}
    relevant_entries = [
        entry for entry in work_entries if any(sk in entry.lower() for sk in jd_skills)
    ]
    relevant_years: Optional[float] = None
    if full_time_years is not None and work_entries:
        rel_ratio = min(1.0, max(0.35, len(relevant_entries) / max(1, len(work_entries)))) if relevant_entries else 0.0
        relevant_years = round(full_time_years * rel_ratio, 1)

    unclear_notes: List[str] = []
    if res_data.get("experience_evidence_unavailable"):
        unclear_notes.append("Full-time employment date ranges were absent or not detected.")
    if project_count > 0:
        unclear_notes.append(f"{project_count} project entry/entries tracked separately (not counted as professional work experience).")
    for rm in requirement_matches:
        if rm.evidence_classification in {"Unclear evidence", "Learning or interest"}:
            unclear_notes.append(f"Unclear/learning context for: {rm.requirement_text[:80]}")

    if req_years is None:
        if full_time_years is not None:
            summary = (
                f"Job description does not specify a minimum years threshold. "
                f"Detected {full_time_years} yrs full-time experience"
                + (f", {internship_years} yrs internship" if internship_years else "")
                + (f", and {project_count} project(s)." if project_count else ".")
            )
            score = 100.0
        elif internship_years is not None:
            summary = (
                f"Job description does not specify a minimum years threshold. "
                f"Detected {internship_years} yrs internship experience and {project_count} project(s) (0 full-time roles)."
            )
            score = 80.0
        else:
            summary = (
                "Job description does not specify a minimum years requirement, and employment duration was not detected in the resume."
            )
            score = 70.0
        return score, ExperienceComparison(
            required_years=None,
            preferred_years=pref_years,
            candidate_years=full_time_years,
            full_time_years=full_time_years,
            internship_years=internship_years,
            internship_months=internship_months,
            project_years=project_years,
            project_count=project_count,
            relevant_years=relevant_years,
            unclear_experience_notes=unclear_notes[:5],
            status="not_specified_in_jd",
            summary=summary,
            resume_experience_entries=work_entries[:8],
            internship_entries=internship_entries[:5],
            project_entries=project_entries[:6],
        )

    if full_time_years is None and internship_years is None:
        return 0.0, ExperienceComparison(
            required_years=req_years,
            preferred_years=pref_years,
            candidate_years=None,
            full_time_years=None,
            internship_years=None,
            internship_months=None,
            project_years=project_years,
            project_count=project_count,
            relevant_years=None,
            unclear_experience_notes=unclear_notes[:5],
            status="unavailable_in_resume",
            summary=(
                f"Job requires {req_years}+ years of experience, but no full-time or internship duration "
                f"was detected in the uploaded resume"
                + (f" ({project_count} project(s) listed separately, not counted as work experience)." if project_count else ".")
            ),
            resume_experience_entries=work_entries[:8],
            internship_entries=internship_entries[:5],
            project_entries=project_entries[:6],
        )

    effective_ft = full_time_years or 0.0
    if effective_ft >= req_years:
        return 100.0, ExperienceComparison(
            required_years=req_years,
            preferred_years=pref_years,
            candidate_years=effective_ft,
            full_time_years=effective_ft,
            internship_years=internship_years,
            internship_months=internship_months,
            project_years=project_years,
            project_count=project_count,
            relevant_years=relevant_years,
            unclear_experience_notes=unclear_notes[:5],
            status="meets_or_exceeds",
            summary=(
                f"Detected {effective_ft} years of full-time professional experience, meeting or exceeding "
                f"the {req_years}+ years requirement."
            ),
            resume_experience_entries=work_entries[:8],
            internship_entries=internship_entries[:5],
            project_entries=project_entries[:6],
        )

    # Full-time experience is below requirement; internships offer bounded partial credit (never >= meets_or_exceeds)
    ft_ratio = (effective_ft / req_years) if req_years > 0 else 0.0
    intern_credit = min(0.25, ((internship_years or 0.0) / req_years) * 0.40) if req_years > 0 else 0.0
    score = round(max(0.0, min(85.0, (ft_ratio + intern_credit) * 100.0)), 2)
    status = "partial_match" if (ft_ratio + intern_credit) >= 0.55 else "below_requirement"

    parts = [
        f"Job requires {req_years}+ years of professional experience.",
        f"Detected {effective_ft} yrs full-time work experience",
    ]
    if internship_years:
        parts.append(f"plus {internship_years} yrs internship experience (partial exposure)")
    if project_count:
        parts.append(f"and {project_count} project(s) (tracked separately, not counted as professional experience)")
    summary = " ".join(parts) + "."

    return score, ExperienceComparison(
        required_years=req_years,
        preferred_years=pref_years,
        candidate_years=effective_ft if full_time_years is not None else 0.0,
        full_time_years=effective_ft if full_time_years is not None else 0.0,
        internship_years=internship_years,
        internship_months=internship_months,
        project_years=project_years,
        project_count=project_count,
        relevant_years=relevant_years,
        unclear_experience_notes=unclear_notes[:5],
        status=status,
        summary=summary,
        resume_experience_entries=work_entries[:8],
        internship_entries=internship_entries[:5],
        project_entries=project_entries[:6],
    )


def _evaluate_education(parsed_resume: dict, parsed_jd: dict) -> tuple[float, EducationComparison]:
    res_data = parsed_resume["structured_data"]
    jd_data = parsed_jd["structured_data"]

    res_quals = res_data.get("education_structured", [])
    if not res_quals:
        res_quals = parse_education_qualifications(
            res_data.get("education", []),
            fallback_text=parsed_resume.get("raw_text", "") if not res_data.get("education") else "",
            is_jd=False,
        )

    jd_quals = jd_data.get("education_structured", [])
    if not jd_quals:
        jd_quals = parse_education_qualifications(
            jd_data.get("required_qualifications", []) + jd_data.get("preferred_qualifications", []),
            is_jd=True,
        )

    eval_out = evaluate_education_requirements(res_quals, jd_quals)

    req_quals = [q["display_name"] for q in jd_quals if q.get("importance_level") != "preferred"]
    pref_quals = [q["display_name"] for q in jd_quals if q.get("importance_level") == "preferred"]
    cand_quals = [q["display_name"] for q in res_quals] or res_data.get("education", [])[:4]

    return float(eval_out["score"]), EducationComparison(
        required_qualifications=req_quals,
        preferred_qualifications=pref_quals,
        candidate_qualifications=cand_quals,
        matched_qualifications=eval_out["matched_qualifications"],
        missing_qualifications=eval_out["missing_qualifications"],
        qualification_level_compatibility=eval_out["qualification_level_compatibility"],
        specialization_compatibility=eval_out["specialization_compatibility"],
        resume_qualifications_structured=res_quals,
        jd_qualifications_structured=jd_quals,
        requirement_evaluations=[EducationRequirementEvaluation(**e) for e in eval_out["requirement_evaluations"]],
        status=eval_out["status"],
        summary=eval_out["summary"],
    )


def compute_hybrid_score(
    parsed_resume: dict,
    parsed_jd: dict,
    hybrid_result: dict,
    custom_weights: Optional[ScoringWeightsInput] = None,
) -> dict:
    """
    Compute the transparent 5-category Estimated Resume-to-Job Compatibility Score:
      1. technical_skills
      2. tools_and_technologies
      3. education
      4. experience
      5. other_requirements (responsibilities, soft skills, and remaining mandatory/preferred items)
    """
    weights = _resolve_weights(custom_weights)
    kw_res = hybrid_result["keyword_result"]
    semantic_score = hybrid_result["semantic_score"]
    missing_items: List[MissingKeywordItem] = hybrid_result["updated_missing"]
    req_matches: List[RequirementMatchDetail] = hybrid_result["requirement_matches"]

    exact_score = kw_res["exact_keyword_score"]
    norm_score = kw_res["normalized_keyword_score"]
    tfidf_score = kw_res["tfidf_similarity_score"]

    tech_score = _compute_weighted_skill_bucket_score(
        kw_res["matched_keywords"], missing_items, is_tools_bucket=False
    )
    tools_score = _compute_weighted_skill_bucket_score(
        kw_res["matched_keywords"], missing_items, is_tools_bucket=True
    )
    exp_score, exp_comparison = _evaluate_experience(parsed_resume, parsed_jd, req_matches)
    edu_score, edu_comparison = _evaluate_education(parsed_resume, parsed_jd)

    # Other job requirements: responsibilities, soft skills, and general requirement sentences
    other_reqs = [
        rm for rm in req_matches
        if rm.requirement_category in {"responsibility", "soft_skill", "general"}
    ]
    if other_reqs:
        other_score = _compute_requirement_bucket_score(other_reqs, fallback=norm_score)
    else:
        soft_matched = [m for m in kw_res["matched_keywords"] if m.category == "soft_skill"]
        soft_missing = [m for m in missing_items if m.category == "soft_skill"]
        if soft_matched or soft_missing:
            other_score = round(
                (sum(_level_weight(m.requirement_level) for m in soft_matched) /
                 max(1.0, sum(_level_weight(m.requirement_level) for m in soft_matched + soft_missing))) * 100.0,
                2,
            )
        else:
            other_score = round(0.5 * norm_score + 0.5 * tfidf_score, 2)

    raw_scores = {
        "technical_skills": tech_score,
        "tools_and_technologies": tools_score,
        "education": edu_score,
        "experience": exp_score,
        "other_requirements": other_score,
    }

    descriptions = {
        "technical_skills": "Evidence-weighted alignment on languages, frameworks, databases, and ML/AI skills (mandatory 2x vs preferred 1x; skills-only mentions weighted 0.45x).",
        "tools_and_technologies": "Evidence-weighted coverage of development tools, DevOps, and cloud platforms.",
        "education": "Structured degree-level and academic discipline compatibility (BCA/BSc/BTech/BE/MCA/Diploma).",
        "experience": "Full-time professional experience vs required years (internships & projects evaluated separately).",
        "other_requirements": "Mandatory/preferred weighting across responsibilities, soft skills, and general job requirements.",
    }

    components: Dict[str, ScoreComponentDetail] = {}
    overall = 0.0
    formula_parts: List[str] = []

    for key, weight in weights.items():
        sc = raw_scores[key]
        contrib = round(sc * weight, 2)
        overall += sc * weight
        components[key] = ScoreComponentDetail(
            score=round(sc, 2),
            weight=weight,
            weighted_contribution=contrib,
            description=descriptions[key],
        )
        formula_parts.append(f"{key}({sc:.1f}% × {weight:.2f})")

    overall_score = round(max(0.0, min(100.0, overall)), 2)

    # Mandatory and Preferred requirement coverage percentages (based on requirement_matches first, fallback to keywords)
    mand_reqs = [rm for rm in req_matches if rm.importance_level == "mandatory"]
    pref_reqs = [rm for rm in req_matches if rm.importance_level == "preferred"]

    if mand_reqs:
        mand_earned = sum(_requirement_match_credit(rm.match_classification) for rm in mand_reqs)
        mandatory_cov_pct = round((mand_earned / len(mand_reqs)) * 100.0, 1)
    else:
        mand_matched = [m for m in kw_res["matched_keywords"] if m.requirement_level == "mandatory"]
        mand_missing = [m for m in missing_items if m.requirement_level == "mandatory"]
        mand_total = len(mand_matched) + len(mand_missing)
        mandatory_cov_pct = round((len(mand_matched) / mand_total) * 100.0, 1) if mand_total else tech_score

    if pref_reqs:
        pref_earned = sum(_requirement_match_credit(rm.match_classification) for rm in pref_reqs)
        preferred_cov_pct = round((pref_earned / len(pref_reqs)) * 100.0, 1)
    else:
        pref_matched = [m for m in kw_res["matched_keywords"] if m.requirement_level == "preferred"]
        pref_missing = [m for m in missing_items if m.requirement_level == "preferred"]
        pref_total = len(pref_matched) + len(pref_missing)
        preferred_cov_pct = round((len(pref_matched) / pref_total) * 100.0, 1) if pref_total else norm_score

    responsibilities_score = _compute_requirement_bucket_score(
        req_matches,
        categories={"responsibility"},
        fallback=other_score,
    )

    breakdown = ScoreBreakdown(
        components=components,
        formula_explanation="Estimated Compatibility Score = " + " + ".join(formula_parts) + f" = {overall_score:.2f}%",
        methodology_notes=[
            "Scores combine 5 weighted categories: Technical Skills, Tools & Technologies, Education, Experience, and Other Requirements.",
            "Mandatory requirements carry 2.0x weight compared to 1.0x for preferred requirements.",
            "Skills demonstrated in work experience (1.0x), internships (0.80x), or projects (0.75x) outweigh skills-section-only mentions (0.45x).",
            "Related technologies (e.g., Flask vs FastAPI, MySQL vs PostgreSQL) are never counted as exact matches.",
        ],
    )

    unmet = UnmetRequirements(
        mandatory_unmet=sorted(m.keyword for m in missing_items if m.requirement_level == "mandatory"),
        preferred_unmet=sorted(m.keyword for m in missing_items if m.requirement_level == "preferred"),
        general_unmet=sorted(m.keyword for m in missing_items if m.requirement_level == "general"),
    )

    return {
        "overall_score": overall_score,
        "exact_keyword_score": exact_score,
        "normalized_keyword_score": norm_score,
        "tfidf_similarity_score": tfidf_score,
        "semantic_similarity_score": semantic_score,
        "technical_skills_score": tech_score,
        "tools_and_technologies_score": tools_score,
        "other_requirements_score": other_score,
        "required_qualifications_score": edu_score,
        "preferred_qualifications_score": preferred_cov_pct,
        "responsibilities_score": responsibilities_score,
        "experience_score": exp_score,
        "education_score": edu_score,
        "mandatory_coverage_pct": mandatory_cov_pct,
        "preferred_coverage_pct": preferred_cov_pct,
        "weights_used": weights,
        "score_breakdown": breakdown,
        "experience_comparison": exp_comparison,
        "education_comparison": edu_comparison,
        "unmet_requirements": unmet,
    }
