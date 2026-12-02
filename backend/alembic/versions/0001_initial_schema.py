"""Initial normalized CareerFit AI schema using explicit Alembic DDL.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-25 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("email_masked", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=16), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("version_label", sa.String(length=64), nullable=False),
        sa.Column("candidate_name", sa.String(length=255), nullable=True),
        sa.Column("contact_email_masked", sa.String(length=255), nullable=True),
        sa.Column("contact_phone_detected", sa.Boolean(), nullable=False),
        sa.Column("contact_location", sa.String(length=255), nullable=True),
        sa.Column("contact_links", JSONType, nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("raw_text_redacted", sa.Text(), nullable=False),
        sa.Column("structured_data", JSONType, nullable=False),
        sa.Column("extraction_metadata", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_resumes_user_id", "resumes", ["user_id"])
    op.create_index("ix_resumes_content_hash", "resumes", ["content_hash"])

    op.create_table(
        "resume_sections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("section_type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("sentences_json", JSONType, nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_resume_sections_resume_id", "resume_sections", ["resume_id"])

    op.create_table(
        "job_descriptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("structured_data", JSONType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "job_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("job_description_id", sa.Uuid(), nullable=False),
        sa.Column("requirement_text", sa.Text(), nullable=False),
        sa.Column("requirement_type", sa.String(length=40), nullable=False),
        sa.Column("importance_level", sa.String(length=20), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("extracted_skills", JSONType, nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["job_description_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_job_requirements_job_description_id", "job_requirements", ["job_description_id"])

    op.create_table(
        "extracted_skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("canonical_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("subcategory", sa.String(length=50), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("canonical_name"),
    )
    op.create_index("ix_extracted_skills_canonical_name", "extracted_skills", ["canonical_name"], unique=True)

    op.create_table(
        "skill_aliases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("alias", sa.String(length=120), nullable=False),
        sa.Column("case_sensitive", sa.Boolean(), nullable=False),
        sa.Column("context_hint", sa.String(length=120), nullable=True),
        sa.ForeignKeyConstraint(["skill_id"], ["extracted_skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("skill_id", "alias", "case_sensitive", name="uq_skill_alias_variant"),
    )
    op.create_index("ix_skill_aliases_skill_id", "skill_aliases", ["skill_id"])
    op.create_index("ix_skill_aliases_alias", "skill_aliases", ["alias"])

    op.create_table(
        "analysis_results",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("job_description_id", sa.Uuid(), nullable=False),
        sa.Column("overall_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("exact_keyword_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("normalized_keyword_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("tfidf_similarity_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("semantic_similarity_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("technical_skills_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("required_qualifications_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("preferred_qualifications_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("responsibilities_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("experience_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("education_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("mandatory_coverage_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("preferred_coverage_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("weights_used", JSONType, nullable=False),
        sa.Column("score_breakdown", JSONType, nullable=False),
        sa.Column("experience_comparison", JSONType, nullable=False),
        sa.Column("education_comparison", JSONType, nullable=False),
        sa.Column("skill_category_breakdown", JSONType, nullable=False),
        sa.Column("keyword_analysis", JSONType, nullable=False),
        sa.Column("semantic_matches", JSONType, nullable=False),
        sa.Column("unmet_requirements", JSONType, nullable=False),
        sa.Column("resume_only_keywords", JSONType, nullable=False),
        sa.Column("ml_summary", JSONType, nullable=False),
        sa.Column("shap_summary", JSONType, nullable=False),
        sa.Column("llm_structured_output", JSONType, nullable=False),
        sa.Column("explanation_summary", sa.Text(), nullable=False),
        sa.Column("explanation_source", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_description_id"], ["job_descriptions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_analysis_results_resume_id", "analysis_results", ["resume_id"])
    op.create_index("ix_analysis_results_job_description_id", "analysis_results", ["job_description_id"])

    op.create_table(
        "requirement_matches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("job_requirement_id", sa.Uuid(), nullable=True),
        sa.Column("requirement_text", sa.Text(), nullable=False),
        sa.Column("importance_level", sa.String(length=20), nullable=False),
        sa.Column("requirement_category", sa.String(length=50), nullable=False),
        sa.Column("match_classification", sa.String(length=64), nullable=False),
        sa.Column("match_type", sa.String(length=40), nullable=False),
        sa.Column("evidence_classification", sa.String(length=64), nullable=False),
        sa.Column("calibrated_confidence", sa.Float(), nullable=True),
        sa.Column("exact_match_score", sa.Float(), nullable=False),
        sa.Column("semantic_similarity", sa.Float(), nullable=False),
        sa.Column("context_similarity", sa.Float(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("shap_contributions", JSONType, nullable=False),
        sa.Column("matched_skills", JSONType, nullable=False),
        sa.Column("missing_skills", JSONType, nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_requirement_id"], ["job_requirements.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_requirement_matches_analysis_id", "requirement_matches", ["analysis_id"])
    op.create_index("ix_requirement_matches_job_requirement_id", "requirement_matches", ["job_requirement_id"])

    op.create_table(
        "evidence_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("requirement_match_id", sa.Uuid(), nullable=False),
        sa.Column("resume_section_id", sa.Uuid(), nullable=True),
        sa.Column("section_type", sa.String(length=50), nullable=False),
        sa.Column("sentence_text", sa.Text(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("sentence_index", sa.Integer(), nullable=False),
        sa.Column("match_type", sa.String(length=40), nullable=False),
        sa.Column("evidence_classification", sa.String(length=64), nullable=False),
        sa.Column("similarity_score", sa.Float(), nullable=False),
        sa.Column("matched_terms", JSONType, nullable=False),
        sa.ForeignKeyConstraint(["requirement_match_id"], ["requirement_matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resume_section_id"], ["resume_sections.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_records_requirement_match_id", "evidence_records", ["requirement_match_id"])
    op.create_index("ix_evidence_records_resume_section_id", "evidence_records", ["resume_section_id"])


def downgrade() -> None:
    op.drop_table("evidence_records")
    op.drop_table("requirement_matches")
    op.drop_table("analysis_results")
    op.drop_table("skill_aliases")
    op.drop_table("extracted_skills")
    op.drop_table("job_requirements")
    op.drop_table("job_descriptions")
    op.drop_table("resume_sections")
    op.drop_table("resumes")
    op.drop_table("users")
