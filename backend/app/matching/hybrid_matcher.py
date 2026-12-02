"""Component E: Hybrid matching orchestrator combining Exact, Semantic, Context, XGBoost, and SHAP."""

from __future__ import annotations

from collections import Counter
from typing import Dict

from app.database.schemas import KeywordAnalysisSummary
from app.matching.evidence_matcher import map_requirements_to_evidence
from app.matching.exact_matcher import run_exact_and_normalized_matching
from app.matching.semantic_matcher import compute_semantic_matching


def run_hybrid_matching(parsed_resume: dict, parsed_jd: dict) -> dict:
    """
    Execute all 4 independent matching components plus XGBoost classification and SHAP attribution,
    and build grounded summaries for visual analytics and requirement-level explanations.
    """
    # 1. Exact & Normalized Phrase Matching + Frequency + Negation Filtering
    kw_res = run_exact_and_normalized_matching(parsed_resume, parsed_jd)
    negated_keys = kw_res.get("negated_keys", set())

    # 2. Semantic Matching (Sentence Transformer) excluding strictly distinct look-alike pairs
    resume_terms = sorted(
        set(
            parsed_resume["structured_data"].get("technical_skills", [])
            + parsed_resume["structured_data"].get("soft_skills", [])
            + parsed_resume.get("domain_keywords", [])
        )
    )
    if negated_keys:
        resume_terms = [t for t in resume_terms if t.lower() not in negated_keys]

    semantic_score, semantic_matches, updated_missing = compute_semantic_matching(
        resume_text=parsed_resume["raw_text"],
        jd_text=parsed_jd["raw_text"],
        resume_terms=resume_terms,
        missing_items=kw_res["missing_keywords"],
    )

    # 3. Context-Aware Requirement-to-Evidence Mapping + Education/Experience + XGBoost + SHAP
    matched_kw_map = {m.normalized_keyword: m for m in kw_res["matched_keywords"]}
    requirement_matches = map_requirements_to_evidence(
        parsed_resume=parsed_resume,
        parsed_jd=parsed_jd,
        matched_keyword_map=matched_kw_map,
    )

    # Aggregate ML classification distribution & global SHAP drivers
    class_counts = Counter(rm.match_classification for rm in requirement_matches)
    shap_totals: Dict[str, list[float]] = {}
    for rm in requirement_matches:
        for s in rm.shap_contributions:
            shap_totals.setdefault(s.feature_label, []).append(abs(s.shap_value))

    global_shap = [
        {
            "feature_label": label,
            "mean_abs_shap": round(sum(vals) / len(vals), 4),
        }
        for label, vals in shap_totals.items()
        if vals
    ]
    global_shap.sort(key=lambda x: -x["mean_abs_shap"])

    # Evidence Strength distribution across matched technical skills & tools
    tech_matched = [
        m for m in kw_res["matched_keywords"]
        if m.category in {"technical_skill", "tool_technology"}
    ]
    ev_strength_counts = {
        "work_experience": 0,
        "internships": 0,
        "projects": 0,
        "skills_section_only": 0,
        "learning_or_unclear": 0,
    }
    for m in tech_matched:
        ec = m.evidence_classification
        if ec == "Demonstrated professional experience":
            ev_strength_counts["work_experience"] += 1
        elif ec == "Demonstrated internship experience":
            ev_strength_counts["internships"] += 1
        elif ec == "Demonstrated project experience":
            ev_strength_counts["projects"] += 1
        elif ec == "Skills-section mention":
            ev_strength_counts["skills_section_only"] += 1
        else:
            ev_strength_counts["learning_or_unclear"] += 1

    # Requirement status summary for Doughnut chart (matched, related, missing, uncertain/verification)
    req_status_summary = {
        "matched": sum(1 for rm in requirement_matches if rm.match_classification in {"Exact match", "Equivalent skill"}),
        "related": sum(1 for rm in requirement_matches if rm.match_classification == "Related skill"),
        "insufficient_evidence": sum(
            1 for rm in requirement_matches if rm.match_classification == "Mentioned but insufficient evidence"
        ),
        "missing": sum(1 for rm in requirement_matches if rm.match_classification == "Missing"),
        "uncertain": sum(1 for rm in requirement_matches if rm.match_classification == "Uncertain"),
    }

    # Mandatory vs Preferred fulfilled/unfulfilled summary for stacked bar chart
    mand_pref_summary = {
        "mandatory": {"fulfilled": 0, "partial": 0, "unfulfilled": 0},
        "preferred": {"fulfilled": 0, "partial": 0, "unfulfilled": 0},
        "general": {"fulfilled": 0, "partial": 0, "unfulfilled": 0},
    }
    for rm in requirement_matches:
        lvl = rm.importance_level if rm.importance_level in mand_pref_summary else "general"
        if rm.match_classification in {"Exact match", "Equivalent skill"}:
            mand_pref_summary[lvl]["fulfilled"] += 1
        elif rm.match_classification in {"Related skill", "Mentioned but insufficient evidence", "Uncertain"}:
            mand_pref_summary[lvl]["partial"] += 1
        else:
            mand_pref_summary[lvl]["unfulfilled"] += 1

    # Skills summary lists for Section B
    demonstrated_matched_skills = sorted(
        m.keyword for m in tech_matched
        if m.match_classification in {"Exact match", "Equivalent skill"}
    )
    equivalent_skills = sorted(
        m.keyword for m in tech_matched
        if m.match_classification == "Equivalent skill"
    )
    skills_requiring_verification = sorted(
        {
            m.keyword for m in tech_matched
            if m.match_classification == "Mentioned but insufficient evidence"
        }
        | {
            sk
            for rm in requirement_matches
            if rm.match_classification in {"Uncertain", "Mentioned but insufficient evidence"}
            for sk in (rm.matched_skills or rm.missing_skills)
        }
    )
    related_skill_labels = sorted(
        {f"{sm.jd_term} (related: {sm.resume_term})" for sm in semantic_matches}
    )
    missing_skill_names = sorted(
        m.keyword for m in updated_missing
        if m.category in {"technical_skill", "tool_technology"}
    )

    uncertain_keywords = sorted(
        {
            sk
            for rm in requirement_matches
            if rm.match_classification in {"Uncertain", "Mentioned but insufficient evidence"}
            for sk in (rm.matched_skills or rm.missing_skills)
        }
    )

    keyword_analysis = KeywordAnalysisSummary(
        exact_matches=[m for m in kw_res["matched_keywords"] if m.match_type == "exact"],
        normalized_matches=[m for m in kw_res["matched_keywords"] if m.match_type == "normalized"],
        missing_keywords=updated_missing,
        repeated_jd_keywords=kw_res["repeated_jd_keywords"],
        repeated_resume_keywords=kw_res["repeated_resume_keywords"],
        uncertain_keywords=uncertain_keywords,
        related_keywords=semantic_matches,
        evidence_strength_summary=ev_strength_counts,
        mandatory_vs_preferred_summary=mand_pref_summary,
        requirement_status_summary=req_status_summary,
        skills_summary={
            "matched_skills": demonstrated_matched_skills,
            "equivalent_skills": equivalent_skills,
            "related_skills": related_skill_labels,
            "skills_requiring_verification": skills_requiring_verification,
            "missing_skills": missing_skill_names,
        },
    )

    return {
        "keyword_result": kw_res,
        "semantic_score": semantic_score,
        "semantic_matches": semantic_matches,
        "updated_missing": updated_missing,
        "requirement_matches": requirement_matches,
        "keyword_analysis": keyword_analysis,
        "ml_summary": {
            "total_requirements_evaluated": len(requirement_matches),
            "class_distribution": dict(class_counts),
        },
        "shap_summary": {
            "top_global_drivers": global_shap[:8],
            "disclaimer": "Mean |SHAP| shows average feature attribution across requirements, not proof of candidate skill possession.",
        },
    }
