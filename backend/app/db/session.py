"""Database engine and session management.

Sync SQLAlchemy is used deliberately: it is the simplest reliable fit for
Supabase Postgres (transaction pooler) and Alembic, and FastAPI runs `def`
endpoints/dependencies in a threadpool so the event loop is not blocked.

The engine is created lazily — importing this module never connects.
"""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.errors import AppError, ErrorCode

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine | None:
    """Return the shared engine, or None when DATABASE_URL is not configured."""
    global _engine, _SessionLocal
    if _engine is None:
        url = get_settings().database_url
        if not url:
            return None
        _engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            pool_recycle=300,
        )
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def reset_engine() -> None:
    """Test helper: drop cached engine/session factory."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None


def get_session_factory() -> sessionmaker[Session] | None:
    get_engine()
    return _SessionLocal


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a scoped session."""
    factory = get_session_factory()
    if factory is None:
        raise AppError(
            status_code=503,
            code=ErrorCode.DB_UNAVAILABLE,
            message="Database is not configured.",
        )
    session = factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database() -> str:
    """Quick connectivity probe for the health endpoint. Returns a status string."""
    engine = get_engine()
    if engine is None:
        return "unconfigured"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "up"
    except Exception:
        return "down"


def set_user_context(session: Session, user_id: str) -> None:
    """Set the RLS user context for the current transaction.

    Must be called after BEGIN and before any RLS-protected query.
    Uses SET LOCAL so the value is scoped to the transaction.
    """
    session.execute(
        text("SELECT set_config('app.user_id', :uid, true)"),
        {"uid": str(user_id)},
    )
