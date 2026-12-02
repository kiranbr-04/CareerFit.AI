"""Repository helpers for persisting and querying normalized CareerFit AI records."""

from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.database.models import (
    AnalysisResult,
    ExtractedSkill,
    JobDescription,
    JobRequirement,
    RequirementMatch,
    Resume,
    ResumeSection,
    User,
)


def get_or_create_default_user(db: Session) -> User:
    stmt = select(User).where(User.email.is_(None)).limit(1)
    user = db.execute(stmt).scalar_one_or_none()
    if user is None:
        user = User(display_name="Personal Job Seeker")
        db.add(user)
        db.flush()
    return user


def create_resume_record(
    db: Session,
    *,
    parsed_resume: dict,
    user_id: Optional[UUID] = None,
    version_label: str = "v1",
) -> Resume:
    owner_id = user_id or get_or_create_default_user(db).id
    existing_count = (
        db.query(Resume)
        .filter(Resume.file_name == parsed_resume["file_name"], Resume.user_id == owner_id)
        .count()
    )
    computed_version = version_label if existing_count == 0 else f"v{existing_count + 1}"

    resume = Resume(
        user_id=owner_id,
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


def create_jd_record(
    db: Session,
    *,
    parsed_jd: dict,
    user_id: Optional[UUID] = None,
    company_name: Optional[str] = None,
) -> JobDescription:
    owner_id = user_id or get_or_create_default_user(db).id
    jd = JobDescription(
        user_id=owner_id,
        title=parsed_jd["title"],
        company_name=company_name.strip()[:255] if company_name and company_name.strip() else None,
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


def get_analysis_with_relations(db: Session, analysis_id: UUID) -> Optional[AnalysisResult]:
    stmt = (
        select(AnalysisResult)
        .options(
            joinedload(AnalysisResult.resume).joinedload(Resume.sections),
            joinedload(AnalysisResult.job_description).joinedload(JobDescription.requirements),
            joinedload(AnalysisResult.requirement_matches).joinedload(RequirementMatch.evidence_records),
        )
        .where(AnalysisResult.id == analysis_id)
    )
    return db.execute(stmt).unique().scalar_one_or_none()


def list_analyses_with_relations(
    db: Session,
    *,
    owner_id: Optional[UUID] = None,
    include_unowned: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> List[AnalysisResult]:
    stmt = (
        select(AnalysisResult)
        .options(
            joinedload(AnalysisResult.resume),
            joinedload(AnalysisResult.job_description),
        )
        .order_by(AnalysisResult.created_at.desc())
    )
    if owner_id is not None:
        if include_unowned:
            stmt = stmt.where(or_(AnalysisResult.user_id == owner_id, AnalysisResult.user_id.is_(None)))
        else:
            stmt = stmt.where(AnalysisResult.user_id == owner_id)
    stmt = stmt.limit(limit).offset(offset)
    return list(db.execute(stmt).unique().scalars().all())


def get_taxonomy_from_db(db: Session) -> List[ExtractedSkill]:
    stmt = select(ExtractedSkill).options(joinedload(ExtractedSkill.aliases)).order_by(ExtractedSkill.canonical_name)
    return list(db.execute(stmt).unique().scalars().all())
