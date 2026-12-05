"""User-scoped service for managing analysis history, resume records, and comparisons."""

from __future__ import annotations

from typing import List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.models import AnalysisResult, JobDescription, Resume
from app.database.repositories import get_analysis_with_relations, list_analyses_with_relations
from app.database.schemas import (
    AnalysisCompareResponse,
    AnalysisHistoryItem,
    AnalysisResultResponse,
    JobDescriptionDetail,
    ResumeDetail,
)
from app.services.analysis_service import (
    build_jd_detail,
    build_resume_detail,
    serialize_analysis_result,
)


def list_analysis_history(db: Session, *, user_id: UUID, limit: int = 50, offset: int = 0) -> List[AnalysisHistoryItem]:
    rows = list_analyses_with_relations(db, user_id=user_id, limit=limit, offset=offset)
    items: List[AnalysisHistoryItem] = []
    for row in rows:
        exp_status = (row.experience_comparison or {}).get("status", "unknown")
        edu_status = (row.education_comparison or {}).get("status", "unknown")
        kw_data = row.keyword_analysis or {}
        matched_cnt = len(kw_data.get("exact_matches", [])) + len(kw_data.get("normalized_matches", []))
        missing_cnt = len(kw_data.get("missing_keywords", []))
        items.append(
            AnalysisHistoryItem(
                id=row.id,
                created_at=row.created_at,
                resume_id=row.resume_id,
                resume_file_name=row.resume.file_name,
                resume_version_label=row.resume.version_label or "v1",
                job_description_id=row.job_description_id,
                job_title=row.job_description.title,
                overall_score=float(row.overall_score),
                keyword_matching_percentage=float(row.normalized_keyword_score),
                technical_skills_matching_percentage=float(row.technical_skills_score),
                mandatory_coverage_pct=float(row.mandatory_coverage_pct),
                matched_count=matched_cnt,
                missing_count=missing_cnt,
                experience_status=exp_status,
                education_status=edu_status,
            )
        )
    return items


def get_analysis_detail(db: Session, analysis_id: UUID, *, user_id: UUID) -> AnalysisResultResponse:
    record = get_analysis_with_relations(db, analysis_id, user_id=user_id)
    if record is None:
        raise LookupError("Analysis report not found.")
    return serialize_analysis_result(record)


def delete_analysis(db: Session, analysis_id: UUID, *, user_id: UUID) -> None:
    record = db.get(AnalysisResult, analysis_id)
    if record is None or record.user_id != user_id:
        raise LookupError("Analysis report not found.")
    db.delete(record)
    db.commit()


def compare_analyses(db: Session, analysis_ids: List[UUID], *, user_id: UUID) -> AnalysisCompareResponse:
    ordered: List[AnalysisResultResponse] = []
    for aid in analysis_ids:
        rec = get_analysis_with_relations(db, aid, user_id=user_id)
        if rec is not None:
            ordered.append(serialize_analysis_result(rec))

    if len(ordered) < 2:
        raise LookupError("At least two valid saved analyses are required for comparison.")

    matched_sets = [{m.keyword for m in a.matched_keywords} for a in ordered]
    missing_sets = [{m.keyword for m in a.missing_keywords} for a in ordered]

    shared_matched = sorted(set.intersection(*matched_sets)) if matched_sets else []
    common_missing = sorted(set.intersection(*missing_sets)) if missing_sets else []

    summary = [
        {
            "analysis_id": str(a.id),
            "job_title": a.job_description.title,
            "resume_file_name": a.resume.file_name,
            "resume_version_label": a.resume.version_label,
            "overall_score": a.overall_score,
            "keyword_matching_percentage": a.keyword_matching_percentage,
            "technical_skills_matching_percentage": a.technical_skills_matching_percentage,
            "mandatory_coverage_pct": a.mandatory_coverage_pct,
            "semantic_similarity_score": a.semantic_similarity_score,
            "experience_score": a.experience_score,
            "education_score": a.education_score,
            "matched_count": len(a.matched_keywords),
            "missing_count": len(a.missing_keywords),
            "created_at": a.created_at.isoformat(),
        }
        for a in ordered
    ]

    baseline = ordered[0]
    base_matched = {m.keyword for m in baseline.matched_keywords}
    version_deltas = []
    for cand in ordered[1:]:
        cand_matched = {m.keyword for m in cand.matched_keywords}
        version_deltas.append(
            {
                "baseline_analysis_id": str(baseline.id),
                "baseline_label": f"{baseline.resume.file_name} ({baseline.resume.version_label})",
                "compared_analysis_id": str(cand.id),
                "compared_label": f"{cand.resume.file_name} ({cand.resume.version_label})",
                "overall_score_delta": round(cand.overall_score - baseline.overall_score, 2),
                "technical_skills_delta": round(
                    cand.technical_skills_matching_percentage - baseline.technical_skills_matching_percentage,
                    2,
                ),
                "mandatory_coverage_delta": round(
                    cand.mandatory_coverage_pct - baseline.mandatory_coverage_pct,
                    2,
                ),
                "newly_matched_keywords": sorted(cand_matched - base_matched),
                "no_longer_matched_keywords": sorted(base_matched - cand_matched),
            }
        )

    return AnalysisCompareResponse(
        analyses=ordered,
        shared_matched_keywords=shared_matched,
        common_missing_keywords=common_missing,
        score_summary=summary,
        version_comparison_deltas=version_deltas,
    )


def list_resumes(db: Session, *, user_id: UUID, limit: int = 50) -> List[ResumeDetail]:
    stmt = (
        select(Resume)
        .options(joinedload(Resume.sections))
        .where(Resume.user_id == user_id)
        .order_by(Resume.created_at.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).unique().scalars().all()
    return [build_resume_detail(r) for r in rows]


def get_resume_detail(db: Session, resume_id: UUID, *, user_id: UUID) -> ResumeDetail:
    stmt = (
        select(Resume)
        .options(joinedload(Resume.sections))
        .where(Resume.id == resume_id, Resume.user_id == user_id)
    )
    record = db.execute(stmt).unique().scalar_one_or_none()
    if record is None:
        raise LookupError("Resume not found.")
    return build_resume_detail(record)


def delete_resume(db: Session, resume_id: UUID, *, user_id: UUID) -> None:
    record = db.get(Resume, resume_id)
    if record is None or record.user_id != user_id:
        raise LookupError("Resume not found.")
    db.delete(record)
    db.commit()


def list_job_descriptions(db: Session, *, user_id: UUID, limit: int = 50) -> List[JobDescriptionDetail]:
    stmt = (
        select(JobDescription)
        .where(JobDescription.user_id == user_id)
        .order_by(JobDescription.created_at.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).scalars().all()
    return [build_jd_detail(jd) for jd in rows]
