from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CareerFit AI"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://careerfit:careerfit_dev_password@localhost:5433/careerfit_db"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle: int = 1800
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_resume_size_mb: int = 5

    # Auth / Token Configuration
    auth_secret_key: str = "careerfit-local-dev-secret-change-in-env"
    auth_token_expire_hours: int = 72

    # AI / NLP settings
    spacy_model: str = "en_core_web_sm"
    embedding_model: str = "all-MiniLM-L6-v2"
    allow_model_download: bool = True

    # Configurable Transparent 5-Category Scoring Weights (normalized automatically)
    weight_technical_skills: float = 0.30
    weight_tools_and_technologies: float = 0.15
    weight_education: float = 0.15
    weight_experience: float = 0.20
    weight_other_requirements: float = 0.20

    # Optional LLM integration
    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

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
