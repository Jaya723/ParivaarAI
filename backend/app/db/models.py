"""SQLAlchemy models for the foundation schema.

Iteration 0 scope: identity profile + operational tables only.
Business tables (people, memories, chat_*, intentions, interactions,
experiences) arrive in later iterations per docs/planning/03_DATABASE_DESIGN.md.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.db.base import Base, TimestampMixin, UUIDPkMixin


class AppUser(Base, UUIDPkMixin, TimestampMixin):
    """Application profile linked 1:1 to Supabase auth.users (id == auth uid)."""

    __tablename__ = "app_users"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True
    )  # equals auth.users.id; inserted by backend on first request
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    preferred_language: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="en"
    )
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    terms_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    auto_memory_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        CheckConstraint(
            "preferred_language IN ('en','hi','hinglish')",
            name="preferred_language_allowed",
        ),
        Index("ix_app_users_email", "email"),
    )


class AiUsageEvent(Base, UUIDPkMixin):
    """AI provider usage/cost metadata. NEVER stores prompts or content."""

    __tablename__ = "ai_usage_events"

    user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("app_users.id", ondelete="SET NULL"),
        nullable=True,
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    model: Mapped[str] = mapped_column(String(60), nullable=False)
    capability: Mapped[str] = mapped_column(String(30), nullable=False)
    input_units: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_units: Mapped[int | None] = mapped_column(Integer, nullable=True)
    credits_used: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    provider_request_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "capability IN ('llm','stt','tts')", name="capability_allowed"
        ),
        CheckConstraint(
            "status IN ('success','failed','timeout','rate_limited')",
            name="status_allowed",
        ),
        Index("ix_ai_usage_events_user_created", "user_id", created_at.desc()),
        Index("ix_ai_usage_events_created", "created_at"),
    )


class ApplicationLog(Base, UUIDPkMixin):
    """Backend-only operational log. RLS denies all client access (added later)."""

    __tablename__ = "application_logs"

    level: Mapped[str] = mapped_column(String(10), nullable=False)
    component: Mapped[str] = mapped_column(String(60), nullable=False)
    operation: Mapped[str] = mapped_column(String(60), nullable=False)
    request_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    user_id_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata", JSONB, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("level IN ('INFO','WARNING','ERROR')", name="level_allowed"),
        Index("ix_application_logs_created", created_at.desc()),
        Index("ix_application_logs_level_created", "level", created_at.desc()),
        Index("ix_application_logs_request", "request_id"),
    )


# Referenced for Alembic target metadata completeness in later iterations.
__all__ = ["AppUser", "AiUsageEvent", "ApplicationLog"]
