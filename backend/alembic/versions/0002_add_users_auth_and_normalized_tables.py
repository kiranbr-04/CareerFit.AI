"""Add user authentication fields, JD company/ownership, and normalized skill/education/experience tables.

Revision ID: 0002_auth_and_normalized_tables
Revises: 0001_initial_schema
Create Date: 2026-11-26 01:10:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_auth_and_normalized_tables"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Extend users table for account authentication (without dropping existing workspace rows)
    op.add_column("users", sa.Column("email", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # 2. Extend job_descriptions with user_id ownership and optional company_name
    op.add_column("job_descriptions", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.add_column("job_descriptions", sa.Column("company_name", sa.String(length=255), nullable=True))
    op.create_foreign_key(
        "fk_job_descriptions_user_id",
        "job_descriptions",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_job_descriptions_user_id", "job_descriptions", ["user_id"])
    op.create_index("ix_job_descriptions_created_at", "job_descriptions", ["created_at"])

    # 3. Extend analysis_results with user_id ownership and analysis_status
    op.add_column("analysis_results", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.add_column(
        "analysis_results",
        sa.Column("analysis_status", sa.String(length=32), nullable=False, server_default="completed"),
    )
    op.create_foreign_key(
        "fk_analysis_results_user_id",
        "analysis_results",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_analysis_results_user_id", "analysis_results", ["user_id"])
    op.create_index("ix_analysis_results_created_at", "analysis_results", ["created_at"])
    op.create_index("ix_resumes_created_at", "resumes", ["created_at"])

    # Backfill existing analysis_results.user_id from owning resumes.user_id safely
    op.execute(
        """
        UPDATE analysis_results ar
        SET user_id = r.user_id
        FROM resumes r
        WHERE ar.resume_id = r.id AND ar.user_id IS NULL
        """
    )

    # 4. Create normalized analysis_skills table
    op.create_table(
        "analysis_skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("skill_name", sa.String(length=160), nullable=False),
        sa.Column("normalized_skill_name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("requirement_level", sa.String(length=20), nullable=False),
        sa.Column("match_status", sa.String(length=64), nullable=False),
        sa.Column("evidence_source", sa.String(length=64), nullable=True),
        sa.Column("resume_evidence", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_analysis_skills_analysis_id", "analysis_skills", ["analysis_id"])
    op.create_index("ix_analysis_skills_normalized_skill_name", "analysis_skills", ["normalized_skill_name"])
    op.create_index("ix_analysis_skills_match_status", "analysis_skills", ["match_status"])

    # 5. Create normalized education_comparisons table
    op.create_table(
        "education_comparisons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("resume_degree", sa.String(length=255), nullable=True),
        sa.Column("required_degree", sa.String(length=255), nullable=True),
        sa.Column("resume_level", sa.String(length=80), nullable=True),
        sa.Column("required_level", sa.String(length=80), nullable=True),
        sa.Column("discipline", sa.String(length=160), nullable=True),
        sa.Column("compatibility_status", sa.String(length=64), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("analysis_id"),
    )
    op.create_index("ix_education_comparisons_analysis_id", "education_comparisons", ["analysis_id"], unique=True)

    # 6. Create normalized experience_comparisons table
    op.create_table(
        "experience_comparisons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_id", sa.Uuid(), nullable=False),
        sa.Column("required_experience", sa.Float(), nullable=True),
        sa.Column("detected_experience", sa.Float(), nullable=True),
        sa.Column("internship_experience", sa.Float(), nullable=True),
        sa.Column("project_experience", sa.Text(), nullable=True),
        sa.Column("compatibility_status", sa.String(length=64), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["analysis_id"], ["analysis_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("analysis_id"),
    )
    op.create_index("ix_experience_comparisons_analysis_id", "experience_comparisons", ["analysis_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_experience_comparisons_analysis_id", table_name="experience_comparisons")
    op.drop_table("experience_comparisons")

    op.drop_index("ix_education_comparisons_analysis_id", table_name="education_comparisons")
    op.drop_table("education_comparisons")

    op.drop_index("ix_analysis_skills_match_status", table_name="analysis_skills")
    op.drop_index("ix_analysis_skills_normalized_skill_name", table_name="analysis_skills")
    op.drop_index("ix_analysis_skills_analysis_id", table_name="analysis_skills")
    op.drop_table("analysis_skills")

    op.drop_index("ix_resumes_created_at", table_name="resumes")
    op.drop_index("ix_analysis_results_created_at", table_name="analysis_results")
    op.drop_index("ix_analysis_results_user_id", table_name="analysis_results")
    op.drop_constraint("fk_analysis_results_user_id", "analysis_results", type_="foreignkey")
    op.drop_column("analysis_results", "analysis_status")
    op.drop_column("analysis_results", "user_id")

    op.drop_index("ix_job_descriptions_created_at", table_name="job_descriptions")
    op.drop_index("ix_job_descriptions_user_id", table_name="job_descriptions")
    op.drop_constraint("fk_job_descriptions_user_id", "job_descriptions", type_="foreignkey")
    op.drop_column("job_descriptions", "company_name")
    op.drop_column("job_descriptions", "user_id")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_column("users", "password_hash")
    op.drop_column("users", "email")
