"""Repository helpers for persisting and querying user-scoped CareerFit AI records."""

from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.models import (
    AnalysisResult,
    ExtractedSkill,
    JobDescription,
    JobRequirement,
    RequirementMatch,
    Resume,
    ResumeSection,
)


def create_resume_record(
    db: Session,
    *,
    parsed_resume: dict,
    user_id: UUID,
    version_label: str = "v1",
) -> Resume:
    existing_count = (
        db.query(Resume)
        .filter(
            Resume.user_id == user_id,
            Resume.file_name == parsed_resume["file_name"],
        )
        .count()
    )
    computed_version = version_label if existing_count == 0 else f"v{existing_count + 1}"

    resume = Resume(
        user_id=user_id,
        file_name=parsed_resume["file_name"],
        file_type=parsed_resume["file_type"],
        file_size_bytes=parsed_resume["file_size_bytes"],
        content_hash=parsed_resume["content_hash"],
        version_label=computed_version,
        candidate_name=parsed_resume["candidate_name"],
        contact_email_masked=parsed_resume["contact_email_masked"],
        contact_phone_detected=parsed_resume["contact_phone_detected"],
        contact_location=parsed_resume["contact_location"],
        contact_links=parsed_resume["contact_links"],
        raw_text=parsed_resume["raw_text"],
        raw_text_redacted=parsed_resume["raw_text_redacted"],
        structured_data=parsed_resume["structured_data"],
        extraction_metadata=parsed_resume.get("extraction_metadata", {}),
    )
    db.add(resume)
    db.flush()

    for idx, sec in enumerate(parsed_resume.get("sections", [])):
        db.add(
            ResumeSection(
                resume_id=resume.id,
                section_type=sec["section_type"],
                title=sec["title"],
                content=sec["content"],
                sentences_json=sec.get("sentences", []),
                page_number=sec.get("page_number"),
                order_index=idx,
            )
        )
    db.flush()
    return resume


def create_jd_record(db: Session, *, parsed_jd: dict, user_id: UUID) -> JobDescription:
    jd = JobDescription(
        user_id=user_id,
        title=parsed_jd["title"],
        raw_text=parsed_jd["raw_text"],
        structured_data=parsed_jd["structured_data"],
    )
    db.add(jd)
    db.flush()

    for idx, req in enumerate(parsed_jd["structured_data"].get("requirement_items", [])):
        db.add(
            JobRequirement(
                job_description_id=jd.id,
                requirement_text=req["requirement_text"],
                requirement_type=req.get("requirement_type", "skill"),
                importance_level=req.get("importance_level", "general"),
                category=req.get("category", "general"),
                extracted_skills=req.get("extracted_skills", []),
                order_index=idx,
            )
        )
    db.flush()
    return jd


def get_analysis_with_relations(
    db: Session,
    analysis_id: UUID,
    user_id: Optional[UUID] = None,
) -> Optional[AnalysisResult]:
    stmt = (
        select(AnalysisResult)
        .options(
            joinedload(AnalysisResult.resume).selectinload(Resume.sections),
            joinedload(AnalysisResult.job_description).selectinload(JobDescription.requirements),
            selectinload(AnalysisResult.requirement_matches).selectinload(RequirementMatch.evidence_records),
        )
        .where(AnalysisResult.id == analysis_id)
    )
    if user_id is not None:
        stmt = stmt.where(AnalysisResult.user_id == user_id)
    return db.execute(stmt).unique().scalar_one_or_none()


def list_analyses_with_relations(
    db: Session,
    *,
    user_id: UUID,
    limit: int = 50,
    offset: int = 0,
) -> List[AnalysisResult]:
    stmt = (
        select(AnalysisResult)
        .options(
            joinedload(AnalysisResult.resume),
            joinedload(AnalysisResult.job_description),
        )
        .where(AnalysisResult.user_id == user_id)
        .order_by(AnalysisResult.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.execute(stmt).unique().scalars().all())


def get_taxonomy_from_db(db: Session) -> List[ExtractedSkill]:
    stmt = select(ExtractedSkill).options(joinedload(ExtractedSkill.aliases)).order_by(ExtractedSkill.canonical_name)
    return list(db.execute(stmt).unique().scalars().all())
