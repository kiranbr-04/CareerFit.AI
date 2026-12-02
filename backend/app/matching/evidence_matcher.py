"""Component D: Sentence-level Requirement-to-Evidence Mapper with Education, Experience, Context, XGBoost, and SHAP."""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np

from app.database.schemas import EvidenceItem, RequirementMatchDetail, ShapFeatureContribution
from app.matching.semantic_matcher import compute_sentence_similarity_matrix
from app.ml.classifier import classify_requirement_features
from app.ml.explainability import explain_requirement_prediction
from app.nlp.context_analyzer import classify_sentence_context
from app.nlp.education_matcher import compare_single_qualification, parse_education_qualifications
from app.nlp.skill_normalizer import (
    are_strictly_distinct_unrelated,
    compile_phrase_pattern,
    get_related_skills,
)


def _evaluate_qualification_requirement(
    req_text: str,
    importance: str,
    req_category: str,
    parsed_resume: dict,
) -> Optional[RequirementMatchDetail]:
    """Evaluate a qualification/education requirement using the structured education matcher."""
    jd_quals = parse_education_qualifications([req_text], is_jd=True, importance_override=importance)
    if not jd_quals:
        return None

    res_quals = parsed_resume.get("structured_data", {}).get("education_structured", [])
    if not res_quals:
        res_lines = parsed_resume.get("structured_data", {}).get("education", [])
        res_quals = parse_education_qualifications(res_lines, is_jd=False)

    # Locate actual education sentences in resume for grounded evidence
    edu_sentences = [
        loc for loc in parsed_resume.get("sentence_locations", [])
        if loc.get("section_type") == "education"
    ]

    if not res_quals:
        return RequirementMatchDetail(
            requirement_text=req_text,
            importance_level=importance if importance in {"mandatory", "preferred", "general"} else "general",
            requirement_category=req_category,
            match_classification="Missing",
            match_type="education_structured",
            evidence_classification="Unclear evidence",
            source_section=None,
            calibrated_confidence=None,
            confidence_note="Structured education evaluation",
            exact_match_score=0.0,
            semantic_similarity=0.0,
            context_similarity=0.0,
            explanation=(
                f"Educational requirement '{jd_quals[0]['display_name']}' was not found in the uploaded resume. "
                "This reflects absence of detected text rather than certainty that the candidate lacks the degree."
            ),
            matched_skills=[],
            missing_skills=[q["display_name"] for q in jd_quals],
            evidence_records=[],
            shap_contributions=[],
        )

    best_cmp = None
    best_cand = None
    for req_q in jd_quals:
        for cand_q in res_quals:
            cmp_res = compare_single_qualification(cand_q, req_q)
            if best_cmp is None or cmp_res["credit"] > best_cmp["credit"]:
                best_cmp = cmp_res
                best_cand = cand_q

    assert best_cmp is not None and best_cand is not None
    status = best_cmp["status"]
    if status == "Exact match":
        match_cls = "Exact match"
    elif status == "Equivalent":
        match_cls = "Equivalent skill"
    elif status == "Related; evaluate discipline":
        match_cls = "Related skill"
    elif status == "Not automatically equivalent":
        match_cls = "Uncertain"
    else:
        match_cls = "Missing"

    ev_records: List[EvidenceItem] = []
    if edu_sentences:
        loc = edu_sentences[0]
        ev_records.append(
            EvidenceItem(
                section_type="education",
                sentence_text=loc["text"],
                page_number=loc.get("page_number"),
                sentence_index=int(loc.get("sentence_index", 0)),
                match_type="education_structured",
                evidence_classification="Skills-section mention",
                similarity_score=round(best_cmp["credit"], 4),
                matched_terms=[best_cand["display_name"]],
            )
        )
    elif best_cand.get("raw_text"):
        ev_records.append(
            EvidenceItem(
                section_type="education",
                sentence_text=best_cand["raw_text"],
                page_number=1,
                sentence_index=0,
                match_type="education_structured",
                evidence_classification="Skills-section mention",
                similarity_score=round(best_cmp["credit"], 4),
                matched_terms=[best_cand["display_name"]],
            )
        )

    return RequirementMatchDetail(
        requirement_text=req_text,
        importance_level=importance if importance in {"mandatory", "preferred", "general"} else "general",
        requirement_category=req_category,
        match_classification=match_cls,
        match_type="education_structured",
        evidence_classification="Skills-section mention",
        source_section="education" if ev_records else None,
        calibrated_confidence=round(best_cmp["credit"], 4),
        confidence_note=f"Structured education classification: {status}",
        exact_match_score=round(best_cmp["credit"] * 100.0, 2),
        semantic_similarity=round(best_cmp["credit"] * 100.0, 2),
        context_similarity=round(best_cmp["credit"] * 100.0, 2),
        explanation=best_cmp["explanation"],
        matched_skills=[best_cand["display_name"]] if best_cmp["credit"] >= 0.45 else [],
        missing_skills=[] if best_cmp["credit"] >= 0.75 else [jd_quals[0]["display_name"]],
        related_skills=[best_cand["display_name"]] if status in {"Related; evaluate discipline", "Not automatically equivalent"} else [],
        evidence_records=ev_records,
        shap_contributions=[],
    )


def _evaluate_experience_requirement(
    req_text: str,
    importance: str,
    req_category: str,
    parsed_resume: dict,
    parsed_jd: dict,
) -> RequirementMatchDetail:
    """Evaluate an experience requirement without counting projects as professional work experience."""
    res_data = parsed_resume.get("structured_data", {})
    req_years = parsed_jd.get("structured_data", {}).get("required_experience_years")
    full_time_years = res_data.get("full_time_experience_years")
    internship_years = res_data.get("internship_experience_years")
    project_count = int(res_data.get("project_count") or len(res_data.get("projects", [])))

    work_locs = [
        loc for loc in parsed_resume.get("sentence_locations", [])
        if loc.get("section_type") == "experience"
    ]
    intern_locs = [
        loc for loc in parsed_resume.get("sentence_locations", [])
        if loc.get("section_type") == "internships"
    ]

    ev_records: List[EvidenceItem] = []
    for loc in (work_locs[:2] or intern_locs[:2]):
        ev_class = "Demonstrated professional experience" if loc.get("section_type") == "experience" else "Demonstrated internship experience"
        ev_records.append(
            EvidenceItem(
                section_type=loc.get("section_type", "experience"),
                sentence_text=loc["text"],
                page_number=loc.get("page_number"),
                sentence_index=int(loc.get("sentence_index", 0)),
                match_type="experience_duration",
                evidence_classification=ev_class,
                similarity_score=1.0 if loc.get("section_type") == "experience" else 0.5,
                matched_terms=[],
            )
        )

    if req_years is None:
        if full_time_years is not None:
            cls = "Exact match"
            ev_cls = "Demonstrated professional experience"
            src = "experience"
            exp_text = f"Detected {full_time_years} years of full-time professional experience."
            score_pct = 100.0
        elif internship_years is not None:
            cls = "Related skill"
            ev_cls = "Demonstrated internship experience"
            src = "internships"
            exp_text = f"Detected {internship_years} years of internship experience (no full-time roles detected)."
            score_pct = 65.0
        else:
            cls = "Missing"
            ev_cls = "Unclear evidence"
            src = None
            exp_text = "No professional work experience duration was detected in the uploaded resume."
            score_pct = 0.0
    elif full_time_years is not None and full_time_years >= req_years:
        cls = "Exact match"
        ev_cls = "Demonstrated professional experience"
        src = "experience"
        exp_text = f"Detected {full_time_years} years of full-time work experience, meeting the {req_years}+ years requirement."
        score_pct = 100.0
    elif full_time_years is not None and full_time_years > 0:
        ratio = full_time_years / req_years
        cls = "Related skill" if ratio >= 0.5 else "Mentioned but insufficient evidence"
        ev_cls = "Demonstrated professional experience"
        src = "experience"
        exp_text = (
            f"Detected {full_time_years} years of full-time work experience vs {req_years}+ years required"
            + (f" (plus {internship_years} yrs internship)" if internship_years else "")
            + (f" ({project_count} projects tracked separately)" if project_count else "")
            + "."
        )
        score_pct = round(min(99.0, ratio * 100.0), 1)
    elif internship_years is not None and internship_years > 0:
        cls = "Mentioned but insufficient evidence"
        ev_cls = "Demonstrated internship experience"
        src = "internships"
        exp_text = (
            f"Job requires {req_years}+ years of experience. Resume shows {internship_years} years of internship "
            f"experience and {project_count} project(s), with 0 full-time professional roles detected. "
            "Internships and projects are tracked separately and projects are not counted as professional work experience."
        )
        score_pct = round(min(45.0, (internship_years / req_years) * 50.0), 1)
    else:
        cls = "Missing"
        ev_cls = "Unclear evidence"
        src = None
        exp_text = (
            f"Job requires {req_years}+ years of professional experience. No full-time or internship duration "
            f"was detected in the uploaded resume"
            + (f" ({project_count} project(s) found, not counted as work experience)." if project_count else ".")
        )
        score_pct = 0.0

    return RequirementMatchDetail(
        requirement_text=req_text,
        importance_level=importance if importance in {"mandatory", "preferred", "general"} else "general",
        requirement_category=req_category,
        match_classification=cls,
        match_type="experience_duration",
        evidence_classification=ev_cls,
        source_section=src,
        calibrated_confidence=round(score_pct / 100.0, 4),
        confidence_note="Duration-based experience comparison",
        exact_match_score=score_pct,
        semantic_similarity=score_pct,
        context_similarity=score_pct,
        explanation=exp_text,
        matched_skills=[],
        missing_skills=[],
        evidence_records=ev_records,
        shap_contributions=[],
    )


def map_requirements_to_evidence(
    parsed_resume: dict,
    parsed_jd: dict,
    matched_keyword_map: Dict[str, object],
) -> List[RequirementMatchDetail]:
    """
    Map every JD requirement sentence to resume evidence using:
    - Structured education & duration-based experience evaluators where applicable
    - Phrase-aware exact/alias matching, domain-related technology verification, and negation filtering
    - SentenceTransformer cosine similarity, 7-class context classification, XGBoost, and SHAP
    """
    req_items: List[dict] = parsed_jd["structured_data"].get("requirement_items", [])
    if not req_items:
        return []

    sentence_locs: List[dict] = parsed_resume.get("sentence_locations", [])
    resume_sentences = [loc["text"] for loc in sentence_locs]
    jd_sentences = [r["requirement_text"] for r in req_items]

    sim_matrix, _used_st = compute_sentence_similarity_matrix(jd_sentences, resume_sentences)
    resume_hits = parsed_resume.get("taxonomy_hits", {})

    # Exclude purely negated skills from valid resume hits
    valid_resume_hits: Dict[str, dict] = {}
    negated_skills_set: set[str] = set()
    for k, info in resume_hits.items():
        if k in matched_keyword_map:
            valid_resume_hits[k] = info
        else:
            # Check if any non-negated sentence has it
            has_non_neg = False
            for loc in sentence_locs:
                sent = loc.get("text", "")
                sec = loc.get("section_type", "other")
                for sf in [info["canonical"], *info.get("matched_surface_forms", [])]:
                    if compile_phrase_pattern(sf, case_sensitive=False).search(sent):
                        if not classify_sentence_context(sent, sec)["is_negated"]:
                            has_non_neg = True
                            break
                if has_non_neg:
                    break
            if has_non_neg:
                valid_resume_hits[k] = info
            else:
                negated_skills_set.add(k)

    valid_canonicals = {info["canonical"] for info in valid_resume_hits.values()}
    results: List[RequirementMatchDetail] = []

    for r_idx, req in enumerate(req_items):
        req_text = req["requirement_text"]
        req_type = req.get("requirement_type", "skill")
        importance = req.get("importance_level", "general")
        req_category = req.get("category", "general")
        req_skills: List[str] = req.get("extracted_skills", [])

        # Specialized structured evaluators for education & experience requirements
        if req_type == "qualification":
            edu_detail = _evaluate_qualification_requirement(req_text, importance, req_category, parsed_resume)
            if edu_detail is not None:
                results.append(edu_detail)
                continue

        if req_type == "experience" and not req_skills:
            results.append(_evaluate_experience_requirement(req_text, importance, req_category, parsed_resume, parsed_jd))
            continue

        matched_skills: List[str] = []
        missing_skills: List[str] = []
        related_skills_found: List[str] = []
        related_notes: List[str] = []
        exact_hits = 0
        alias_hits = 0
        negated_req_skills: List[str] = []

        for sk in req_skills:
            sk_key = sk.lower()
            if sk_key in valid_resume_hits:
                matched_skills.append(sk)
                mk_obj = matched_keyword_map.get(sk_key)
                if mk_obj is not None and getattr(mk_obj, "match_type", "exact") == "normalized":
                    alias_hits += 1
                else:
                    exact_hits += 1
            else:
                if sk_key in negated_skills_set:
                    negated_req_skills.append(sk)
                missing_skills.append(sk)
                for rel_name, rel_note in get_related_skills(sk):
                    if rel_name in valid_canonicals and not are_strictly_distinct_unrelated(sk, rel_name):
                        related_skills_found.append(rel_name)
                        related_notes.append(f"{sk} ↔ {rel_name}: {rel_note}")

        related_skills_found = sorted(set(related_skills_found))

        # Score candidate resume sentences for this requirement
        candidate_evidence: List[tuple[float, dict, dict, List[str], str]] = []
        sim_row = sim_matrix[r_idx] if len(resume_sentences) > 0 else np.zeros(0)

        search_terms = list(dict.fromkeys(req_skills + related_skills_found))

        for s_idx, loc in enumerate(sentence_locs):
            sent = loc["text"]
            sec = loc.get("section_type", "other")
            sem_sim = float(sim_row[s_idx]) if s_idx < len(sim_row) else 0.0

            terms_in_sent: List[str] = []
            for sk in search_terms:
                if compile_phrase_pattern(sk, case_sensitive=False).search(sent):
                    terms_in_sent.append(sk)
                else:
                    hit_info = valid_resume_hits.get(sk.lower())
                    if hit_info:
                        for sf in hit_info.get("matched_surface_forms", []):
                            if compile_phrase_pattern(sf, case_sensitive=False).search(sent):
                                terms_in_sent.append(sk)
                                break

            term_overlap_ratio = (len(set(terms_in_sent)) / max(1, len(req_skills))) if req_skills else 0.0
            ctx = classify_sentence_context(sent, sec)

            # Prioritize demonstrated work/internship/project sections over summary/skills mentions
            sec_bonus = 0.32 if sec in {"experience", "internships", "projects"} else (0.08 if sec == "skills" else 0.05)
            rank_score = (
                0.43 * min(1.0, term_overlap_ratio)
                + 0.25 * sem_sim
                + sec_bonus * float(ctx["evidence_section_score"])
            )
            if ctx["is_negated"] and not (set(terms_in_sent) & set(matched_skills)):
                # Only surface negated sentence if it's directly about a missing/negated req skill
                if any(compile_phrase_pattern(nsk, case_sensitive=False).search(sent) for nsk in negated_req_skills):
                    candidate_evidence.append((0.2, loc, ctx, sorted(set(terms_in_sent)), "negated"))
            elif terms_in_sent or sem_sim >= 0.40:
                if set(terms_in_sent) & set(matched_skills):
                    match_t = "exact"
                elif set(terms_in_sent) & set(related_skills_found):
                    match_t = "related_skill"
                else:
                    match_t = "semantic_related"
                candidate_evidence.append((rank_score, loc, ctx, sorted(set(terms_in_sent)), match_t))

        candidate_evidence.sort(key=lambda item: item[0], reverse=True)
        top_evidence = candidate_evidence[:3]

        # Also check matched_keyword_map for strongest section across all matched skills
        strong_kw_evidences = [
            matched_keyword_map[sk.lower()]
            for sk in matched_skills
            if sk.lower() in matched_keyword_map
            and getattr(matched_keyword_map[sk.lower()], "evidence_classification", "") in {
                "Demonstrated professional experience",
                "Demonstrated internship experience",
                "Demonstrated project experience",
            }
        ]

        if top_evidence:
            _best_rank, best_loc, best_ctx, _best_terms, best_match_t = top_evidence[0]
            best_s_idx = sentence_locs.index(best_loc)
            best_sem_sim = float(sim_row[best_s_idx]) if best_s_idx < len(sim_row) else 0.0
            ev_class = str(best_ctx["evidence_classification"])
            ev_sec_score = float(best_ctx["experience_context_score"])
            sec_strength = float(best_ctx["evidence_section_score"])
            source_sec = best_loc.get("section_type", "other")
            is_neg = 1.0 if best_ctx["is_negated"] else 0.0
            is_learn = 1.0 if best_ctx["is_learning"] else 0.0
        else:
            best_sem_sim = float(np.max(sim_row)) if len(sim_row) > 0 else 0.0
            best_match_t = "none"
            ev_class = "Unclear evidence"
            ev_sec_score = 0.0
            sec_strength = 0.0
            source_sec = None
            is_neg = 1.0 if negated_req_skills else 0.0
            is_learn = 0.0

        # If top sentence was summary/unclear, prefer demonstrated evidence if matched skills have it
        if ev_class in {"Unclear evidence", "Skills-section mention"} and strong_kw_evidences:
            top_mk = strong_kw_evidences[0]
            ev_class = str(top_mk.evidence_classification)
            source_sec = getattr(top_mk, "source_section", source_sec)
            ev_sec_score = 0.85
            sec_strength = 0.85

        has_exact_flag = 1.0 if (exact_hits > 0 and (not req_skills or len(matched_skills) >= len(req_skills) * 0.5)) else 0.0
        has_alias_flag = 1.0 if (alias_hits > 0 and has_exact_flag == 0.0 and (not req_skills or len(matched_skills) >= len(req_skills) * 0.5)) else 0.0
        exact_ratio = round((len(matched_skills) / len(req_skills)), 4) if req_skills else (1.0 if best_sem_sim >= 0.65 else 0.0)
        context_sim = round(min(1.0, 0.6 * best_sem_sim + 0.4 * ev_sec_score), 4)
        imp_weight = 1.0 if importance == "mandatory" else (0.5 if importance == "preferred" else 0.75)
        cat_match = 1.0 if (matched_skills or related_skills_found) else (0.5 if best_sem_sim >= 0.45 else 0.0)

        features_dict = {
            "exact_keyword_match": has_exact_flag,
            "alias_match": has_alias_flag,
            "semantic_similarity": round(best_sem_sim, 4),
            "context_similarity": context_sim,
            "evidence_section_score": sec_strength,
            "experience_context_score": ev_sec_score,
            "skill_category_match": cat_match,
            "negation_indicator": is_neg,
            "learning_indicator": is_learn,
            "requirement_importance": imp_weight,
        }

        ml_out = classify_requirement_features(features_dict)
        final_class = ml_out["match_classification"]

        # Deterministic anti-false-positive & evidence-verification guardrails
        if negated_req_skills and not matched_skills:
            final_class = "Missing"
            ev_class = "Negated mention"
        elif req_skills and not matched_skills:
            if related_skills_found:
                final_class = "Related skill"
            else:
                final_class = "Missing"
        elif matched_skills and missing_skills:
            # Only partial skills from a multi-skill requirement matched
            if ev_class in {"Skills-section mention", "Learning or interest", "Unclear evidence"}:
                final_class = "Mentioned but insufficient evidence"
            else:
                final_class = "Related skill" if len(matched_skills) < len(req_skills) else final_class
        elif matched_skills and ev_class in {"Skills-section mention", "Learning or interest", "Unclear evidence"}:
            final_class = "Mentioned but insufficient evidence"
        elif matched_skills and alias_hits > 0 and exact_hits == 0:
            final_class = "Equivalent skill"
        elif matched_skills and exact_hits > 0:
            final_class = "Exact match"
        elif not req_skills:
            # Purely descriptive responsibility/general line without taxonomy skill tokens
            if best_sem_sim < 0.35:
                final_class = "Missing"
            elif best_sem_sim < 0.50:
                final_class = "Uncertain"

        shap_items = explain_requirement_prediction(
            ml_out["feature_vector"],
            features_dict,
            ml_out["predicted_class_idx"],
        )

        # Grounded explanation
        if final_class == "Exact match":
            explanation = (
                f"Exact match for {', '.join(matched_skills) or 'requirement'} found in "
                f"'{source_sec or 'resume'}' ({ev_class}; sentence similarity {best_sem_sim * 100:.1f}%)."
            )
        elif final_class == "Equivalent skill":
            explanation = (
                f"Equivalent normalized skill match for {', '.join(matched_skills)} verified via alias normalization "
                f"in '{source_sec or 'resume'}' ({ev_class})."
            )
        elif final_class == "Related skill":
            rel_detail = "; ".join(related_notes[:2]) if related_notes else (
                f"Related evidence under '{ev_class}' (missing: {', '.join(missing_skills) or 'exact phrasing'})."
            )
            explanation = (
                f"Related technology/context detected, not an exact or equivalent match. {rel_detail}"
            )
        elif final_class == "Mentioned but insufficient evidence":
            explanation = (
                f"Term(s) ({', '.join(matched_skills) or 'skill'}) appeared only as '{ev_class}' "
                f"in '{source_sec or 'skills'}' — lacks demonstrated project or work-experience evidence."
            )
        elif final_class == "Missing":
            if negated_req_skills:
                explanation = (
                    f"Explicitly negated in resume for {', '.join(negated_req_skills)}; "
                    "not counted as demonstrated skill."
                )
            else:
                explanation = (
                    f"Not found in the uploaded resume ({', '.join(missing_skills) or 'requirement phrasing'}; "
                    f"max sentence similarity {best_sem_sim * 100:.1f}%). Absence in text does not prove the candidate lacks it."
                )
        else:
            explanation = (
                f"Uncertain alignment (sentence similarity {best_sem_sim * 100:.1f}%, context '{ev_class}'); "
                "manual review of the resume section is recommended."
            )

        evidence_records = [
            EvidenceItem(
                section_type=loc.get("section_type", "other"),
                sentence_text=loc["text"],
                page_number=loc.get("page_number"),
                sentence_index=int(loc.get("sentence_index", 0)),
                match_type=mt,
                evidence_classification=str(ctx["evidence_classification"]),
                similarity_score=round(
                    float(sim_row[sentence_locs.index(loc)]) if sentence_locs.index(loc) < len(sim_row) else 0.0,
                    4,
                ),
                matched_terms=terms,
            )
            for _r, loc, ctx, terms, mt in top_evidence
            if final_class != "Missing" or negated_req_skills
        ]

        results.append(
            RequirementMatchDetail(
                requirement_text=req_text,
                importance_level=importance if importance in {"mandatory", "preferred", "general"} else "general",
                requirement_category=req_category,
                match_classification=final_class,
                match_type=best_match_t,
                evidence_classification=ev_class,
                source_section=source_sec if (final_class != "Missing" or negated_req_skills) else None,
                calibrated_confidence=ml_out["calibrated_confidence"],
                confidence_note=ml_out["confidence_note"],
                exact_match_score=round(exact_ratio * 100.0, 2),
                semantic_similarity=round(best_sem_sim * 100.0, 2),
                context_similarity=round(context_sim * 100.0, 2),
                explanation=explanation,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
                related_skills=related_skills_found,
                evidence_records=evidence_records,
                shap_contributions=[ShapFeatureContribution(**s) for s in shap_items],
            )
        )

    return results
