"""Synchronous PostgreSQL SQLAlchemy engine, Neon-compatible pooling, session dependency, and health helpers."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Generator, Optional

from dotenv import load_dotenv
from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.exc import ArgumentError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings, is_ssl_enabled_url, normalize_database_url

logger = logging.getLogger(__name__)

load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env", override=False)

REQUIRED_TABLES = (
    "users",
    "resumes",
    "job_descriptions",
    "analysis_results",
    "requirement_matches",
    "extracted_skills",
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _build_engine() -> tuple[Optional[Engine], str]:
    settings = get_settings()
    raw_env_url = os.getenv("DATABASE_URL", "") or settings.database_url
    db_url = normalize_database_url(raw_env_url)
    if not db_url:
        logger.warning("DATABASE_URL is not configured or uses a placeholder value.")
        return None, ""

    is_postgres = db_url.startswith("postgresql")
    engine_kwargs: dict = {
        "pool_pre_ping": True,
        "future": True,
    }
    if is_postgres:
        connect_args: dict = {"connect_timeout": 10}
        if is_ssl_enabled_url(db_url):
            connect_args["sslmode"] = "require"
        engine_kwargs.update(
            {
                "pool_size": settings.db_pool_size,
                "max_overflow": settings.db_max_overflow,
                "pool_recycle": settings.db_pool_recycle,
                "connect_args": connect_args,
            }
        )

    try:
        created = create_engine(db_url, **engine_kwargs)
        return created, db_url
    except (ArgumentError, SQLAlchemyError) as exc:
        logger.error("Failed to initialize SQLAlchemy database engine (%s).", type(exc).__name__)
        return None, ""


engine, _ACTIVE_DB_URL = _build_engine()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session with rollback on database error."""
    if engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not configured.",
        )
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as exc:
        logger.warning("Database session rollback triggered (%s).", type(exc).__name__)
        db.rollback()
        raise
    finally:
        db.close()


def seed_taxonomy_if_migrated() -> None:
    """
    Seed baseline skill taxonomy only when Alembic migrations have already created the schema.
    Preserves existing data and never recreates or drops existing tables.
    """
    if engine is None:
        logger.warning("Skipping startup taxonomy check: DATABASE_URL is not configured.")
        return

    from app.nlp.skill_normalizer import seed_taxonomy_to_db

    try:
        insp = inspect(engine)
        if "extracted_skills" not in insp.get_table_names():
            logger.warning("Database schema not initialized yet; run 'alembic upgrade head' before starting.")
            return

        with SessionLocal() as session:
            seed_taxonomy_to_db(session)
        logger.info("Skill taxonomy verified/seeded.")
    except (OperationalError, SQLAlchemyError) as exc:
        logger.warning("Database unreachable during startup taxonomy check (%s).", type(exc).__name__)


def init_db() -> None:
    """Test-only helper for isolated SQLite in-memory schemas; production uses Alembic migrations."""
    if engine is None:
        raise RuntimeError("Cannot initialize schema without a configured database engine.")
    import app.models  # noqa: F401
    from app.nlp.skill_normalizer import seed_taxonomy_to_db

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        seed_taxonomy_to_db(session)


def check_db_health() -> bool:
    """Verify PostgreSQL connectivity without exposing connection credentials."""
    if engine is None:
        return False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.warning("Database health check failed: %s", type(exc).__name__)
        return False


def get_database_health_status() -> dict:
    """
    Run a simple PostgreSQL query and check table accessibility.
    Never exposes DATABASE_URL, usernames, passwords, or hostnames.
    """
    if engine is None:
        return {
            "status": "error",
            "database_connected": False,
            "tables_accessible": False,
            "ssl_enabled": False,
            "detail": "DATABASE_URL is not configured.",
        }

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        insp = inspect(engine)
        existing_tables = set(insp.get_table_names())
        missing = [t for t in REQUIRED_TABLES if t not in existing_tables]
        return {
            "status": "ok" if not missing else "degraded",
            "database_connected": True,
            "tables_accessible": len(missing) == 0,
            "ssl_enabled": is_ssl_enabled_url(_ACTIVE_DB_URL),
            "detail": "PostgreSQL connection healthy." if not missing else "Migrations required.",
        }
    except Exception as exc:
        logger.warning("Database connectivity verification failed (%s).", type(exc).__name__)
        return {
            "status": "error",
            "database_connected": False,
            "tables_accessible": False,
            "ssl_enabled": is_ssl_enabled_url(_ACTIVE_DB_URL),
            "detail": "Unable to reach PostgreSQL database.",
        }
