"""Database engine, connection pooling, session factory, and health/migration helpers."""

from __future__ import annotations

import logging
from typing import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


settings = get_settings()
_is_postgres = settings.database_url.startswith("postgresql")

_engine_kwargs: dict = {
    "pool_pre_ping": True,
    "future": True,
}
if _is_postgres:
    _engine_kwargs.update(
        {
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
            "pool_recycle": settings.db_pool_recycle,
            "connect_args": {"connect_timeout": 5},
        }
    )

engine = create_engine(settings.database_url, **_engine_kwargs)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session with rollback on error."""
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError:
        db.rollback()
        raise
    finally:
        db.close()


def seed_taxonomy_if_migrated() -> None:
    """
    Seed baseline skill taxonomy only when Alembic migrations have already created the schema.
    Does not run Base.metadata.create_all() as a replacement for Alembic migrations.
    """
    from app.nlp.skill_normalizer import seed_taxonomy_to_db

    insp = inspect(engine)
    if "extracted_skills" not in insp.get_table_names():
        logger.warning("Database schema not initialized yet; run 'alembic upgrade head' before starting.")
        return

    with SessionLocal() as session:
        seed_taxonomy_to_db(session)
    logger.info("Skill taxonomy verified/seeded.")


def init_db() -> None:
    """Test-only helper for isolated SQLite in-memory schemas; production uses Alembic migrations."""
    from app.database import models  # noqa: F401
    from app.nlp.skill_normalizer import seed_taxonomy_to_db

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        seed_taxonomy_to_db(session)


def check_db_health() -> bool:
    """Verify PostgreSQL connectivity."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return False
