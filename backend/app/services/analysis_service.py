"""Orchestrates end-to-end resume & JD parsing, hybrid matching, scoring, explanation, and PostgreSQL persistence."""

from __future__ import annotations

import json
import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import (
    AnalysisResult,
    AnalysisSkill,
    EducationComparisonRecord,
    EvidenceRecord,
    ExperienceComparisonRecord,
    JobDescription,
    RequirementMatch,
    Resume,
)
from app.database.repositories import (
    create_jd_record,
    create_resume_record,
    get_analysis_with_relations,
    get_or_create_default_user,
)
from app.database.schemas import (
    AnalysisResultResponse,
    EducationComparison,
    EvidenceItem,
    ExperienceComparison,
    JobDescriptionDetail,
    JobDescriptionStructuredData,
    KeywordAnalysisSummary,
    LLMAnalysisExplanation,
    RequirementMatchDetail,
    ResumeDetail,
    ResumeSectionDetail,
    ResumeStructuredData,
    ScoreBreakdown,
    ScoringWeightsInput,
    SemanticMatchItem,
    ShapFeatureContribution,
    SkillCategoryComparison,
    UnmetRequirements,
)
from app.llm.explanation_service import generate_structured_explanation
from app.matching.hybrid_matcher import run_hybrid_matching
from app.matching.scoring_engine import compute_hybrid_score
from app.nlp.skill_extractor import extract_skills_and_keywords
from app.services.auth_service import verify_ownership
from app.services.jd_parser import parse_job_description
from app.services.resume_parser import parse_resume_file

logger = logging.getLogger(__name__)


def build_resume_detail(resume: Resume) -> ResumeDetail:
    sections_out = [
        ResumeSectionDetail(
            section_type=sec.section_type,
            title=sec.title,
            content=sec.content,
            page_number=sec.page_number,
            sentence_count=len(sec.sentences_json or []),
        )
        for sec in (resume.sections or [])
    ]
    return ResumeDetail(
        id=resume.id,
        file_name=resume.file_name,
        file_type=resume.file_type,
        file_size_bytes=resume.file_size_bytes,
        version_label=resume.version_label or "v1",
        candidate_name_masked=resume.candidate_name,
        contact_email_masked=resume.contact_email_masked,
        contact_phone_detected=resume.contact_phone_detected,
        contact_location=resume.contact_location,
        contact_links=list(resume.contact_links or []),
        structured_data=ResumeStructuredData(**(resume.structured_data or {})),
        raw_text_preview=(resume.raw_text_redacted or "")[:3000],
        sections=sections_out,
        created_at=resume.created_at,
    )


def build_jd_detail(jd: JobDescription) -> JobDescriptionDetail:
    return JobDescriptionDetail(
        id=jd.id,
        title=jd.title,
        company_name=jd.company_name,
        raw_text=jd.raw_text,
        structured_data=JobDescriptionStructuredData(**(jd.structured_data or {})),
        created_at=jd.created_at,
    )


def serialize_analysis_result(analysis: AnalysisResult) -> AnalysisResultResponse:
    kw_analysis = KeywordAnalysisSummary(**(analysis.keyword_analysis or {}))
    matched_items = list(kw_analysis.exact_matches) + list(kw_analysis.normalized_matches)
    missing_items = list(kw_analysis.missing_keywords)

    matched_tech = sorted(
        m.keyword for m in matched_items if m.category in {"technical_skill", "tool_technology"}
    )
    missing_tech = sorted(
        m.keyword for m in missing_items if m.category in {"technical_skill", "tool_technology"}
    )

    req_matches_out = [
        RequirementMatchDetail(
            requirement_text=rm.requirement_text,
            importance_level=rm.importance_level,
            requirement_category=rm.requirement_category,
            match_classification=rm.match_classification,
            match_type=rm.match_type,
            evidence_classification=rm.evidence_classification,
            source_section=(
                rm.evidence_records[0].section_type
                if rm.evidence_records
                else None
            ),
            calibrated_confidence=rm.calibrated_confidence,
            confidence_note=(
                f"Calibrated probability ({rm.calibrated_confidence * 100:.1f}%)"
                if rm.calibrated_confidence is not None
                else "Confidence withheld"
            ),
            exact_match_score=float(rm.exact_match_score),
            semantic_similarity=float(rm.semantic_similarity),
            context_similarity=float(rm.context_similarity),
            explanation=rm.explanation,
            matched_skills=list(rm.matched_skills or []),
            missing_skills=list(rm.missing_skills or []),
            related_skills=[],
            evidence_records=[
                EvidenceItem(
                    section_type=ev.section_type,
                    sentence_text=ev.sentence_text,
                    page_number=ev.page_number,
                    sentence_index=ev.sentence_index,
                    match_type=ev.match_type,
                    evidence_classification=ev.evidence_classification,
                    similarity_score=float(ev.similarity_score),
                    matched_terms=list(ev.matched_terms or []),
                )
                for ev in (rm.evidence_records or [])
            ],
            shap_contributions=[
                ShapFeatureContribution(**item) for item in (rm.shap_contributions or [])
            ],
        )
        for rm in (analysis.requirement_matches or [])
    ]

    llm_out = None
    if analysis.llm_structured_output:
        try:
            llm_out = LLMAnalysisExplanation(**analysis.llm_structured_output)
        except Exception:
            llm_out = None

    sb_dict = dict(analysis.score_breakdown or {})
    sb_comps = sb_dict.get("components", {})
    tools_score = float(sb_comps.get("tools_and_technologies", {}).get("score", 0.0))
    other_score = float(sb_comps.get("other_requirements", {}).get("score", analysis.responsibilities_score or 0.0))

    return AnalysisResultResponse(
        id=analysis.id,
        created_at=analysis.created_at,
        overall_score=float(analysis.overall_score),
        keyword_matching_percentage=float(analysis.normalized_keyword_score),
        technical_skills_matching_percentage=float(analysis.technical_skills_score),
        exact_keyword_score=float(analysis.exact_keyword_score),
        normalized_keyword_score=float(analysis.normalized_keyword_score),
        tfidf_similarity_score=float(analysis.tfidf_similarity_score),
        semantic_similarity_score=float(analysis.semantic_similarity_score),
        technical_skills_score=float(analysis.technical_skills_score),
        tools_and_technologies_score=tools_score,
        other_requirements_score=other_score,
        required_qualifications_score=float(analysis.required_qualifications_score),
        preferred_qualifications_score=float(analysis.preferred_qualifications_score),
        responsibilities_score=float(analysis.responsibilities_score),
        experience_score=float(analysis.experience_score),
        education_score=float(analysis.education_score),
        mandatory_coverage_pct=float(analysis.mandatory_coverage_pct),
        preferred_coverage_pct=float(analysis.preferred_coverage_pct),
        weights_used=dict(analysis.weights_used or {}),
        score_breakdown=ScoreBreakdown(**sb_dict),
        experience_comparison=ExperienceComparison(**(analysis.experience_comparison or {})),
        education_comparison=EducationComparison(**(analysis.education_comparison or {})),
        skill_category_breakdown=[
            SkillCategoryComparison(**item) for item in (analysis.skill_category_breakdown or [])
        ],
        keyword_analysis=kw_analysis,
        matched_keywords=matched_items,
        missing_keywords=missing_items,
        resume_only_keywords=list(analysis.resume_only_keywords or []),
        matched_technical_skills=matched_tech,
        missing_technical_skills=missing_tech,
        semantic_matches=[SemanticMatchItem(**item) for item in (analysis.semantic_matches or [])],
        requirement_matches=req_matches_out,
        unmet_requirements=UnmetRequirements(**(analysis.unmet_requirements or {})),
        ml_summary=dict(analysis.ml_summary or {}),
        shap_summary=dict(analysis.shap_summary or {}),
        llm_structured_output=llm_out,
        explanation_summary=analysis.explanation_summary,
        explanation_source=analysis.explanation_source,
        resume=build_resume_detail(analysis.resume),
        job_description=build_jd_detail(analysis.job_description),
    )


def _rebuild_parsed_resume_from_model(resume: Resume) -> dict:
    skill_bundle = extract_skills_and_keywords(resume.raw_text)
    sentence_locations = []
    for sec in (resume.sections or []):
        for s in (sec.sentences_json or []):
            sentence_locations.append(s)
    if not sentence_locations:
        from app.services.text_preprocessor import split_into_sentences

        sentence_locations = [
            {
                "section_type": "experience",
                "page_number": 1,
                "sentence_index": idx,
                "text": text,
            }
            for idx, text in enumerate(split_into_sentences(resume.raw_text))
        ]
    return {
        "raw_text": resume.raw_text,
        "raw_text_redacted": resume.raw_text_redacted,
        "structured_data": dict(resume.structured_data or {}),
        "taxonomy_hits": skill_bundle["taxonomy_hits"],
        "domain_keywords": skill_bundle["domain_keywords"],
        "sentence_locations": sentence_locations,
    }


def _rebuild_parsed_jd_from_model(jd: JobDescription) -> dict:
    return parse_job_description(jd.raw_text, jd.title)


def parse_weights_json(weights_json: Optional[str]) -> Optional[ScoringWeightsInput]:
    if not weights_json or not weights_json.strip():
        return None
    try:
        payload = json.loads(weights_json)
        return ScoringWeightsInput(**payload)
    except Exception as exc:
        raise ValueError("Invalid weights JSON configuration.") from exc


async def create_and_run_analysis(
    db: Session,
    *,
    job_description_text: Optional[str] = None,
    job_description_id: Optional[UUID] = None,
    job_title: Optional[str] = None,
    company_name: Optional[str] = None,
    resume_id: Optional[UUID] = None,
    filename: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    custom_weights: Optional[ScoringWeightsInput] = None,
    current_user=None,
) -> AnalysisResultResponse:
    """
    Parse resume (or load saved resume_id), parse JD (or load saved job_description_id),
    run hybrid matching + weighted scoring + structured explanation, and persist complete
    normalized + JSONB records in PostgreSQL.
    """
    settings = get_settings()
    owner_id = current_user.id if current_user is not None else get_or_create_default_user(db).id

    if resume_id is not None:
        resume_record = db.get(Resume, resume_id)
        if resume_record is None:
            raise LookupError("Selected resume was not found.")
        verify_ownership(resume_record.user_id, current_user, db)
        parsed_resume = _rebuild_parsed_resume_from_model(resume_record)
    else:
        if not filename or file_bytes is None:
            raise ValueError("Please upload a PDF or DOCX resume, or select a previously uploaded resume.")
        parsed_resume = parse_resume_file(filename, file_bytes, settings.max_resume_size_bytes)
        resume_record = create_resume_record(db, parsed_resume=parsed_resume, user_id=owner_id)

    if job_description_id is not None:
        jd_record = db.get(JobDescription, job_description_id)
        if jd_record is None:
            raise LookupError("Selected job description was not found.")
        verify_ownership(jd_record.user_id, current_user, db)
        parsed_jd = _rebuild_parsed_jd_from_model(jd_record)
    else:
        if not job_description_text or not job_description_text.strip():
            raise ValueError("Please paste a job description or select a saved job description.")
        parsed_jd = parse_job_description(job_description_text, job_title)
        jd_record = create_jd_record(
            db,
            parsed_jd=parsed_jd,
            user_id=owner_id,
            company_name=company_name,
        )

    # 1. Run hybrid matching
    hybrid_result = run_hybrid_matching(parsed_resume, parsed_jd)
    kw_res = hybrid_result["keyword_result"]
    req_matches: list[RequirementMatchDetail] = hybrid_result["requirement_matches"]

    # 2. Configurable weighted scoring
    scoring_result = compute_hybrid_score(
        parsed_resume=parsed_resume,
        parsed_jd=parsed_jd,
        hybrid_result=hybrid_result,
        custom_weights=custom_weights,
    )

    # 3. Structured explanation
    resume_all_skills = list(
        set(
            parsed_resume["structured_data"].get("technical_skills", [])
            + parsed_resume["structured_data"].get("soft_skills", [])
        )
    )
    explanation_text, llm_structured, explanation_source = await generate_structured_explanation(
        job_title=parsed_jd["title"],
        overall_score=scoring_result["overall_score"],
        technical_score=scoring_result["technical_skills_score"],
        keyword_score=scoring_result["normalized_keyword_score"],
        matched_keywords=kw_res["matched_keywords"],
        missing_keywords=hybrid_result["updated_missing"],
        semantic_matches=hybrid_result["semantic_matches"],
        requirement_matches=req_matches,
        experience_cmp=scoring_result["experience_comparison"],
        education_cmp=scoring_result["education_comparison"],
        unmet=scoring_result["unmet_requirements"],
        resume_skills=resume_all_skills,
        resume_text_redacted=parsed_resume.get("raw_text_redacted", parsed_resume["raw_text"]),
    )

    exp_cmp: ExperienceComparison = scoring_result["experience_comparison"]
    edu_cmp: EducationComparison = scoring_result["education_comparison"]

    # 4. Persist AnalysisResult + normalized child rows in PostgreSQL
    analysis_record = AnalysisResult(
        user_id=owner_id,
        resume_id=resume_record.id,
        job_description_id=jd_record.id,
        analysis_status="completed",
        overall_score=scoring_result["overall_score"],
        exact_keyword_score=scoring_result["exact_keyword_score"],
        normalized_keyword_score=scoring_result["normalized_keyword_score"],
        tfidf_similarity_score=scoring_result["tfidf_similarity_score"],
        semantic_similarity_score=scoring_result["semantic_similarity_score"],
        technical_skills_score=scoring_result["technical_skills_score"],
        required_qualifications_score=scoring_result["required_qualifications_score"],
        preferred_qualifications_score=scoring_result["preferred_qualifications_score"],
        responsibilities_score=scoring_result["responsibilities_score"],
        experience_score=scoring_result["experience_score"],
        education_score=scoring_result["education_score"],
        mandatory_coverage_pct=scoring_result["mandatory_coverage_pct"],
        preferred_coverage_pct=scoring_result["preferred_coverage_pct"],
        weights_used=scoring_result["weights_used"],
        score_breakdown=scoring_result["score_breakdown"].model_dump(),
        experience_comparison=exp_cmp.model_dump(),
        education_comparison=edu_cmp.model_dump(),
        skill_category_breakdown=[c.model_dump() for c in kw_res["skill_category_breakdown"]],
        keyword_analysis=hybrid_result["keyword_analysis"].model_dump(),
        semantic_matches=[s.model_dump() for s in hybrid_result["semantic_matches"]],
        unmet_requirements=scoring_result["unmet_requirements"].model_dump(),
        resume_only_keywords=kw_res["resume_only_keywords"],
        ml_summary=hybrid_result["ml_summary"],
        shap_summary=hybrid_result["shap_summary"],
        llm_structured_output=llm_structured.model_dump(),
        explanation_summary=explanation_text,
        explanation_source=explanation_source,
    )
    db.add(analysis_record)
    db.flush()

    # Normalized analysis_skills rows
    for mk in kw_res["matched_keywords"]:
        db.add(
            AnalysisSkill(
                analysis_id=analysis_record.id,
                skill_name=mk.keyword[:160],
                normalized_skill_name=mk.normalized_keyword[:160],
                category=mk.category[:50],
                requirement_level=mk.requirement_level,
                match_status=mk.match_classification,
                evidence_source=mk.source_section or mk.evidence_classification,
                resume_evidence=mk.resume_evidence,
            )
        )
    for miss in hybrid_result["updated_missing"]:
        db.add(
            AnalysisSkill(
                analysis_id=analysis_record.id,
                skill_name=miss.keyword[:160],
                normalized_skill_name=miss.normalized_keyword[:160],
                category=miss.category[:50],
                requirement_level=miss.requirement_level,
                match_status=miss.match_classification,
                evidence_source=miss.closest_semantic_term,
                resume_evidence=miss.relation_note,
            )
        )

    # Normalized education_comparisons row
    cand_q = edu_cmp.resume_qualifications_structured[0] if edu_cmp.resume_qualifications_structured else None
    req_q = edu_cmp.jd_qualifications_structured[0] if edu_cmp.jd_qualifications_structured else None
    db.add(
        EducationComparisonRecord(
            analysis_id=analysis_record.id,
            resume_degree=(cand_q.display_name if cand_q else (", ".join(edu_cmp.candidate_qualifications) or None)),
            required_degree=(req_q.display_name if req_q else (", ".join(edu_cmp.required_qualifications) or None)),
            resume_level=cand_q.level_label if cand_q else None,
            required_level=req_q.level_label if req_q else None,
            discipline=(req_q.academic_discipline if req_q and req_q.academic_discipline else (cand_q.academic_discipline if cand_q else None)),
            compatibility_status=edu_cmp.status,
            score=float(scoring_result["education_score"]),
            explanation=edu_cmp.summary,
        )
    )

    # Normalized experience_comparisons row
    db.add(
        ExperienceComparisonRecord(
            analysis_id=analysis_record.id,
            required_experience=exp_cmp.required_years,
            detected_experience=exp_cmp.full_time_years if exp_cmp.full_time_years is not None else exp_cmp.candidate_years,
            internship_experience=exp_cmp.internship_years,
            project_experience=f"{exp_cmp.project_count} project(s)" + (f" ({exp_cmp.project_years} yrs)" if exp_cmp.project_years else ""),
            compatibility_status=exp_cmp.status,
            score=float(scoring_result["experience_score"]),
            summary=exp_cmp.summary,
        )
    )

    jd_reqs_by_text = {r.requirement_text: r.id for r in (jd_record.requirements or [])}
    sec_by_type = {s.section_type: s.id for s in (resume_record.sections or [])}

    for idx, rm in enumerate(req_matches):
        rm_row = RequirementMatch(
            analysis_id=analysis_record.id,
            job_requirement_id=jd_reqs_by_text.get(rm.requirement_text),
            requirement_text=rm.requirement_text,
            importance_level=rm.importance_level,
            requirement_category=rm.requirement_category,
            match_classification=rm.match_classification,
            match_type=rm.match_type,
            evidence_classification=rm.evidence_classification,
            calibrated_confidence=rm.calibrated_confidence,
            exact_match_score=rm.exact_match_score,
            semantic_similarity=rm.semantic_similarity,
            context_similarity=rm.context_similarity,
            explanation=rm.explanation,
            shap_contributions=[s.model_dump() for s in rm.shap_contributions],
            matched_skills=rm.matched_skills,
            missing_skills=rm.missing_skills,
            order_index=idx,
        )
        db.add(rm_row)
        db.flush()

        for ev in rm.evidence_records:
            db.add(
                EvidenceRecord(
                    requirement_match_id=rm_row.id,
                    resume_section_id=sec_by_type.get(ev.section_type),
                    section_type=ev.section_type,
                    sentence_text=ev.sentence_text,
                    page_number=ev.page_number,
                    sentence_index=ev.sentence_index,
                    match_type=ev.match_type,
                    evidence_classification=ev.evidence_classification,
                    similarity_score=ev.similarity_score,
                    matched_terms=ev.matched_terms,
                )
            )

    db.commit()
    reloaded = get_analysis_with_relations(db, analysis_record.id)
    assert reloaded is not None
    logger.info("Saved analysis %s (overall=%.2f%%).", reloaded.id, float(reloaded.overall_score))
    return serialize_analysis_result(reloaded)
