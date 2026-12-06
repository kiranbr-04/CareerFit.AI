"""Application configuration loaded cleanly via python-dotenv and os.getenv()."""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=_ENV_FILE, override=False)

_PLACEHOLDER_PREFIXES = ("YOUR_", "<", "REPLACE_")


def is_placeholder_value(raw_value: str) -> bool:
    val = (raw_value or "").strip()
    return not val or any(val.upper().startswith(prefix) for prefix in _PLACEHOLDER_PREFIXES)


def normalize_database_url(raw_url: str) -> str:
    """
    Normalize PostgreSQL connection strings for synchronous SQLAlchemy + psycopg3.
    Supports Neon PostgreSQL SSL URLs and standard postgres:// / postgresql:// URIs.
    Returns empty string if unset or still using a placeholder value.
    """
    url = (raw_url or "").strip()
    if is_placeholder_value(url):
        return ""

    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]

    if ".neon.tech" in url and "sslmode=" not in url:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}sslmode=require"
    return url


def is_ssl_enabled_url(database_url: str) -> bool:
    if not database_url:
        return False
    parsed = urlparse(database_url)
    params = parse_qs(parsed.query)
    sslmode = (params.get("sslmode") or [""])[0].lower()
    return sslmode in {"require", "verify-ca", "verify-full"} or ".neon.tech" in (parsed.hostname or "")


def _resolve_database_url() -> str:
    return normalize_database_url(os.getenv("DATABASE_URL", ""))


def _resolve_secret_key() -> str:
    raw = os.getenv("SECRET_KEY") or os.getenv("JWT_SECRET_KEY") or ""
    if is_placeholder_value(raw):
        return secrets.token_hex(32)
    return raw.strip()


class Settings(BaseSettings):
    """Application settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "CareerFit"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = Field(
        default_factory=_resolve_database_url,
        validation_alias=AliasChoices("DATABASE_URL"),
    )
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_url: str = "http://localhost:5173"
    max_resume_size_mb: int = 5
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle: int = 300

    # Authentication & Security
    secret_key: str = Field(
        default_factory=_resolve_secret_key,
        validation_alias=AliasChoices("SECRET_KEY", "JWT_SECRET_KEY"),
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    remember_me_expire_days: int = 14
    password_reset_expire_minutes: int = 30
    login_rate_limit_attempts: int = 5
    login_rate_limit_window_seconds: int = 300
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    # Optional SMTP Configuration (falls back to dev preview links when blank in development)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@careerfit.ai"
    smtp_use_tls: bool = True

    # AI / NLP settings
    spacy_model: str = "en_core_web_sm"
    embedding_model: str = "all-MiniLM-L6-v2"
    allow_model_download: bool = True
    low_memory_mode: bool = False

    # Configurable Hybrid Scoring Weights (normalized automatically across 5 categories)
    weight_technical_skills: float = 0.35
    weight_tools_and_technologies: float = 0.20
    weight_education: float = 0.15
    weight_experience: float = 0.20
    weight_other_requirements: float = 0.10

    # Optional LLM integration
    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_db_url(cls, value: str) -> str:
        return normalize_database_url(str(value))

    @field_validator("secret_key", mode="before")
    @classmethod
    def _normalize_secret_key(cls, value: str) -> str:
        val = str(value or "").strip()
        if is_placeholder_value(val):
            return secrets.token_hex(32)
        return val

    @property
    def jwt_secret_key(self) -> str:
        return self.secret_key

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]
        fe_url = self.frontend_url.strip().rstrip("/")
        if fe_url and fe_url not in origins:
            origins.append(fe_url)
        return origins

    @property
    def max_resume_size_bytes(self) -> int:
        return self.max_resume_size_mb * 1024 * 1024

    def normalized_weights(self) -> dict[str, float]:
        raw = {
            "technical_skills": max(0.0, self.weight_technical_skills),
            "tools_and_technologies": max(0.0, self.weight_tools_and_technologies),
            "education": max(0.0, self.weight_education),
            "experience": max(0.0, self.weight_experience),
            "other_requirements": max(0.0, self.weight_other_requirements),
        }
        total = sum(raw.values())
        if total <= 0:
            n = len(raw)
            return {k: round(1.0 / n, 4) for k in raw}
        return {k: round(v / total, 4) for k, v in raw.items()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
