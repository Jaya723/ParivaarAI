"""initial schema: app_users, ai_usage_events, application_logs

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-25
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("display_name", sa.String(length=80), nullable=True),
        sa.Column(
            "preferred_language",
            sa.String(length=20),
            server_default="en",
            nullable=False,
        ),
        sa.Column("onboarding_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("terms_version", sa.String(length=20), nullable=True),
        sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("auto_memory_enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "preferred_language IN ('en','hi','hinglish')",
            name="ck_app_users_preferred_language_allowed",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_app_users"),
    )
    op.create_index("ix_app_users_email", "app_users", ["email"])

    op.create_table(
        "ai_usage_events",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("model", sa.String(length=60), nullable=False),
        sa.Column("capability", sa.String(length=30), nullable=False),
        sa.Column("input_units", sa.Integer(), nullable=True),
        sa.Column("output_units", sa.Integer(), nullable=True),
        sa.Column("credits_used", sa.Numeric(10, 4), nullable=True),
        sa.Column("provider_request_id", sa.String(length=120), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error_code", sa.String(length=60), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "capability IN ('llm','stt','tts')",
            name="ck_ai_usage_events_capability_allowed",
        ),
        sa.CheckConstraint(
            "status IN ('success','failed','timeout','rate_limited')",
            name="ck_ai_usage_events_status_allowed",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["app_users.id"], ondelete="SET NULL",
            name="fk_ai_usage_events_user_id_app_users",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ai_usage_events"),
    )
    op.create_index(
        "ix_ai_usage_events_user_created",
        "ai_usage_events",
        ["user_id", sa.text("created_at DESC")],
    )
    op.create_index(
        "ix_ai_usage_events_created", "ai_usage_events", ["created_at"]
    )

    op.create_table(
        "application_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("level", sa.String(length=10), nullable=False),
        sa.Column("component", sa.String(length=60), nullable=False),
        sa.Column("operation", sa.String(length=60), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("user_id_hash", sa.String(length=64), nullable=True),
        sa.Column("error_code", sa.String(length=60), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "level IN ('INFO','WARNING','ERROR')",
            name="ck_application_logs_level_allowed",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_application_logs"),
    )
    op.create_index(
        "ix_application_logs_created", "application_logs", [sa.text("created_at DESC")]
    )
    op.create_index(
        "ix_application_logs_level_created",
        "application_logs",
        ["level", sa.text("created_at DESC")],
    )
    op.create_index("ix_application_logs_request", "application_logs", ["request_id"])


def downgrade() -> None:
    op.drop_index("ix_application_logs_request", table_name="application_logs")
    op.drop_index("ix_application_logs_level_created", table_name="application_logs")
    op.drop_index("ix_application_logs_created", table_name="application_logs")
    op.drop_table("application_logs")
    op.drop_index("ix_ai_usage_events_created", table_name="ai_usage_events")
    op.drop_index("ix_ai_usage_events_user_created", table_name="ai_usage_events")
    op.drop_table("ai_usage_events")
    op.drop_index("ix_app_users_email", table_name="app_users")
    op.drop_table("app_users")
