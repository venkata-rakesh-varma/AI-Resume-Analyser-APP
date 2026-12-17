"""Add user auth, refresh tokens, saved jobs, learning progress, and resume user tracking.

Revision ID: 0001_phase11
Revises:
Create Date: 2026-12-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "0001_phase11"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    existing_tables = set(insp.get_table_names())

    # Base tables (for fresh deployments like Docker/CI)
    if "jobs" not in existing_tables:
        op.create_table(
            "jobs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("title", sa.String(150), nullable=False),
            sa.Column("company", sa.String(150)),
            sa.Column("description", sa.Text()),
            sa.Column("experience_level", sa.String(50)),
            sa.Column("location", sa.String(100)),
        )
    if "skills" not in existing_tables:
        op.create_table(
            "skills",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(100), nullable=False, unique=True),
        )
    if "job_skills" not in existing_tables:
        op.create_table(
            "job_skills",
            sa.Column("job_id", sa.Integer(), sa.ForeignKey("jobs.id")),
            sa.Column("skill_id", sa.Integer(), sa.ForeignKey("skills.id")),
        )
    if "resources" not in existing_tables:
        op.create_table(
            "resources",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("skill_name", sa.String(100), nullable=False),
            sa.Column("url", sa.String(500)),
            sa.Column("description", sa.Text()),
        )

    if "users" not in existing_tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("email", sa.String(255), nullable=False),
            sa.Column("full_name", sa.String(150), nullable=False),
            sa.Column("hashed_password", sa.String(255), nullable=False),
            sa.Column("preferred_location", sa.String(100), nullable=True),
            sa.Column("experience_level", sa.String(50), nullable=True),
            sa.Column("years_of_experience", sa.Float(), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_users_email", "users", ["email"], unique=True)

    if "refresh_tokens" not in existing_tables:
        op.create_table(
            "refresh_tokens",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(128), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
        op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)

    if "resumes" not in existing_tables:
        op.create_table(
            "resumes",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("filename", sa.String(255)),
            sa.Column("file_hash", sa.String(64), nullable=True),
            sa.Column("extracted_text", sa.Text()),
            sa.Column("profile", sa.JSON()),
            sa.Column("ats_score", sa.Float(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True, server_default=sa.func.now()),
        )
        op.create_index("ix_resumes_user_id", "resumes", ["user_id"])
        op.create_index("ix_resumes_file_hash", "resumes", ["file_hash"])
    else:
        resume_cols = {col["name"] for col in insp.get_columns("resumes")}
        if "user_id" not in resume_cols:
            op.add_column("resumes", sa.Column("user_id", sa.Integer(), nullable=True))
            op.create_foreign_key(
                "fk_resumes_user_id", "resumes", "users", ["user_id"], ["id"], ondelete="SET NULL"
            )
            op.create_index("ix_resumes_user_id", "resumes", ["user_id"])
        if "file_hash" not in resume_cols:
            op.add_column("resumes", sa.Column("file_hash", sa.String(64), nullable=True))
            op.create_index("ix_resumes_file_hash", "resumes", ["file_hash"])
        if "ats_score" not in resume_cols:
            op.add_column("resumes", sa.Column("ats_score", sa.Float(), nullable=True))
        if "created_at" not in resume_cols:
            op.add_column(
                "resumes",
                sa.Column("created_at", sa.DateTime(timezone=True), nullable=True, server_default=sa.func.now()),
            )

    if "resume_skills" not in existing_tables:
        op.create_table(
            "resume_skills",
            sa.Column("resume_id", sa.Integer(), sa.ForeignKey("resumes.id")),
            sa.Column("skill_id", sa.Integer(), sa.ForeignKey("skills.id")),
        )

    if "saved_jobs" not in existing_tables:
        op.create_table(
            "saved_jobs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("job_id", sa.Integer(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("user_id", "job_id", name="uq_saved_user_job"),
        )
        op.create_index("ix_saved_jobs_user_id", "saved_jobs", ["user_id"])

    if "learning_progress" not in existing_tables:
        op.create_table(
            "learning_progress",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("skill_name", sa.String(100), nullable=False),
            sa.Column("resource_id", sa.Integer(), sa.ForeignKey("resources.id", ondelete="SET NULL"), nullable=True),
            sa.Column("status", sa.String(30), nullable=False, server_default="not_started"),
            sa.Column("progress_percent", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_learning_progress_user_id", "learning_progress", ["user_id"])


def downgrade() -> None:
    op.drop_table("learning_progress")
    op.drop_table("saved_jobs")
    op.drop_table("refresh_tokens")
    op.drop_column("resumes", "created_at")
    op.drop_column("resumes", "ats_score")
    op.drop_column("resumes", "file_hash")
    op.drop_constraint("fk_resumes_user_id", "resumes", type_="foreignkey")
    op.drop_column("resumes", "user_id")
    op.drop_table("users")
