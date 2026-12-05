"""Add full_name, phone_number, verification/terms fields to users and create auth_tokens table.

Revision ID: 0003_auth_tokens_and_profile
Revises: 0002_auth_and_normalized_tables
Create Date: 2026-12-05 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_auth_tokens_and_profile"
down_revision: Union[str, None] = "0002_auth_and_normalized_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    user_cols = {col["name"] for col in inspector.get_columns("users")}
    if "full_name" not in user_cols:
        op.add_column("users", sa.Column("full_name", sa.String(120), nullable=False, server_default="Job Seeker"))
    if "phone_number" not in user_cols:
        op.add_column("users", sa.Column("phone_number", sa.String(32), nullable=True))
    if "is_verified" not in user_cols:
        op.add_column("users", sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
    if "is_active" not in user_cols:
        op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    if "terms_accepted" not in user_cols:
        op.add_column("users", sa.Column("terms_accepted", sa.Boolean(), nullable=False, server_default=sa.false()))
    if "terms_accepted_at" not in user_cols:
        op.add_column("users", sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True))
    if "last_login_at" not in user_cols:
        op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    if "updated_at" not in user_cols:
        op.add_column("users", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))

    # Ensure existing email / password_hash rows are non-null
    op.execute("UPDATE users SET email = COALESCE(email, id::text || '@local.invalid') WHERE email IS NULL")
    op.execute("UPDATE users SET password_hash = COALESCE(password_hash, '') WHERE password_hash IS NULL")
    op.alter_column("users", "email", nullable=False)
    op.alter_column("users", "password_hash", nullable=False)

    if not inspector.has_table("auth_tokens"):
        op.create_table(
            "auth_tokens",
            sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
            sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(128), nullable=False),
            sa.Column("token_type", sa.String(32), nullable=False),
            sa.Column("remember_me", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_auth_tokens_user_id", "auth_tokens", ["user_id"])
        op.create_index("ix_auth_tokens_token_hash", "auth_tokens", ["token_hash"], unique=True)
        op.create_index("ix_auth_tokens_token_type", "auth_tokens", ["token_type"])


def downgrade() -> None:
    op.drop_table("auth_tokens")
