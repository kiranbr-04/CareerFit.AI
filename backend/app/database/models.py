"""Normalized PostgreSQL / SQLAlchemy 2.0 ORM models for CareerFit AI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# Use JSONB on PostgreSQL and standard JSON on SQLite for isolated unit tests
JSONVariant = JSON().with_variant(JSONB, "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered user account or personal workspace owner for resumes, JDs, and analyses."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Personal Workspace")
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True, index=True)
    email_masked: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    resumes: Mapped[list["Resume"]] = relationship(back_populates="user")
    job_descriptions: Mapped[list["JobDescription"]] = relationship(back_populates="user")
    analyses: Mapped[list["AnalysisResult"]] = relationship(back_populates="user")


class Resume(Base):
    """Parsed resume metadata, privacy-protected contact fields, and extracted structure."""

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version_label: Mapped[str] = mapped_column(String(64), nullable=False, default="v1")

    candidate_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_email_masked: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_phone_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    contact_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_links: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)

    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    raw_text_redacted: Mapped[str] = mapped_column(Text, nullable=False)
    structured_data: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    extraction_metadata: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user: Mapped["User | None"] = relationship(back_populates="resumes")
    sections: Mapped[list["ResumeSection"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ResumeSection.order_index",
    )
    analyses: Mapped[list["AnalysisResult"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ResumeSection(Base):
    """Normalized resume sections preserving sentence-level evidence and source locations."""

    __tablename__ = "resume_sections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sentences_json: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship(back_populates="sections")
    evidence_records: Mapped[list["EvidenceRecord"]] = relationship(back_populates="resume_section")


class JobDescription(Base):
    """Parsed job description text, optional company name, and categorized requirements."""

    __tablename__ = "job_descriptions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    structured_data: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user: Mapped["User | None"] = relationship(back_populates="job_descriptions")
    requirements: Mapped[list["JobRequirement"]] = relationship(
        back_populates="job_description",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="JobRequirement.order_index",
    )
    analyses: Mapped[list["AnalysisResult"]] = relationship(
        back_populates="job_description",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class JobRequirement(Base):
    """Individual sentence-level job requirements extracted from a job description."""

    __tablename__ = "job_requirements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    requirement_type: Mapped[str] = mapped_column(String(40), nullable=False, default="skill")
    importance_level: Mapped[str] = mapped_column(String(20), nullable=False, default="general")
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="general")
    extracted_skills: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    job_description: Mapped["JobDescription"] = relationship(back_populates="requirements")
    matches: Mapped[list["RequirementMatch"]] = relationship(back_populates="job_requirement")


class ExtractedSkill(Base):
    """Maintainable canonical skill taxonomy stored in PostgreSQL."""

    __tablename__ = "extracted_skills"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    subcategory: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    aliases: Mapped[list["SkillAlias"]] = relationship(
        back_populates="skill",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class SkillAlias(Base):
    """Normalized aliases, acronyms, and spelling variants linked to a canonical skill."""

    __tablename__ = "skill_aliases"
    __table_args__ = (UniqueConstraint("skill_id", "alias", "case_sensitive", name="uq_skill_alias_variant"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("extracted_skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    alias: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    case_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    context_hint: Mapped[str | None] = mapped_column(String(120), nullable=True)

    skill: Mapped["ExtractedSkill"] = relationship(back_populates="aliases")


class AnalysisResult(Base):
    """Stores hybrid matching scores, explanations, and links to normalized skill/education/experience rows."""

    __tablename__ = "analysis_results"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    analysis_status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")

    overall_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    exact_keyword_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    normalized_keyword_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    tfidf_similarity_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    semantic_similarity_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    technical_skills_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    required_qualifications_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0.0)
    preferred_qualifications_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0.0)
    responsibilities_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0.0)
    experience_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    education_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    mandatory_coverage_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0.0)
    preferred_coverage_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0.0)

    weights_used: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    score_breakdown: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    experience_comparison: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    education_comparison: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    skill_category_breakdown: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    keyword_analysis: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    semantic_matches: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    unmet_requirements: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    resume_only_keywords: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    ml_summary: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    shap_summary: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)
    llm_structured_output: Mapped[dict] = mapped_column(JSONVariant, nullable=False, default=dict)

    explanation_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    explanation_source: Mapped[str] = mapped_column(String(32), nullable=False, default="deterministic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user: Mapped["User | None"] = relationship(back_populates="analyses")
    resume: Mapped["Resume"] = relationship(back_populates="analyses")
    job_description: Mapped["JobDescription"] = relationship(back_populates="analyses")
    requirement_matches: Mapped[list["RequirementMatch"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="RequirementMatch.order_index",
    )
    analysis_skills: Mapped[list["AnalysisSkill"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
    )
    education_comparison_record: Mapped["EducationComparisonRecord | None"] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        uselist=False,
    )
    experience_comparison_record: Mapped["ExperienceComparisonRecord | None"] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        uselist=False,
    )


class RequirementMatch(Base):
    """Per-requirement matching classification, confidence, and explanation."""

    __tablename__ = "requirement_matches"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_requirement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("job_requirements.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    importance_level: Mapped[str] = mapped_column(String(20), nullable=False, default="general")
    requirement_category: Mapped[str] = mapped_column(String(50), nullable=False, default="general")
    match_classification: Mapped[str] = mapped_column(String(64), nullable=False)
    match_type: Mapped[str] = mapped_column(String(40), nullable=False)
    evidence_classification: Mapped[str] = mapped_column(String(64), nullable=False)
    calibrated_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    exact_match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    semantic_similarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    context_similarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    shap_contributions: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    matched_skills: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    missing_skills: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    analysis: Mapped["AnalysisResult"] = relationship(back_populates="requirement_matches")
    job_requirement: Mapped["JobRequirement | None"] = relationship(back_populates="matches")
    evidence_records: Mapped[list["EvidenceRecord"]] = relationship(
        back_populates="requirement_match",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class EvidenceRecord(Base):
    """Sentence-level resume evidence mapped to a matched or candidate job requirement."""

    __tablename__ = "evidence_records"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    requirement_match_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("requirement_matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resume_section_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("resume_sections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    section_type: Mapped[str] = mapped_column(String(50), nullable=False)
    sentence_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sentence_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    match_type: Mapped[str] = mapped_column(String(40), nullable=False)
    evidence_classification: Mapped[str] = mapped_column(String(64), nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    matched_terms: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)

    requirement_match: Mapped["RequirementMatch"] = relationship(back_populates="evidence_records")
    resume_section: Mapped["ResumeSection | None"] = relationship(back_populates="evidence_records")


class AnalysisSkill(Base):
    """Normalized skill-level matching results persisted per analysis."""

    __tablename__ = "analysis_skills"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_name: Mapped[str] = mapped_column(String(160), nullable=False)
    normalized_skill_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="technical_skill")
    requirement_level: Mapped[str] = mapped_column(String(20), nullable=False, default="general")
    match_status: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    evidence_source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resume_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)

    analysis: Mapped["AnalysisResult"] = relationship(back_populates="analysis_skills")


class EducationComparisonRecord(Base):
    """Normalized education compatibility comparison row per analysis."""

    __tablename__ = "education_comparisons"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    resume_degree: Mapped[str | None] = mapped_column(String(255), nullable=True)
    required_degree: Mapped[str | None] = mapped_column(String(255), nullable=True)
    resume_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    required_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    discipline: Mapped[str | None] = mapped_column(String(160), nullable=True)
    compatibility_status: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    analysis: Mapped["AnalysisResult"] = relationship(back_populates="education_comparison_record")


class ExperienceComparisonRecord(Base):
    """Normalized experience compatibility comparison row per analysis."""

    __tablename__ = "experience_comparisons"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    required_experience: Mapped[float | None] = mapped_column(Float, nullable=True)
    detected_experience: Mapped[float | None] = mapped_column(Float, nullable=True)
    internship_experience: Mapped[float | None] = mapped_column(Float, nullable=True)
    project_experience: Mapped[str | None] = mapped_column(Text, nullable=True)
    compatibility_status: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")

    analysis: Mapped["AnalysisResult"] = relationship(back_populates="experience_comparison_record")
