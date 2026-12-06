"""CareerFit AI FastAPI application entrypoint."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database.connection import (
    check_db_health,
    get_database_health_status,
    seed_taxonomy_if_migrated,
)
from app.matching.semantic_matcher import is_embedding_model_ready
from app.ml.classifier import has_ml_artifacts, is_ml_model_ready
from app.routes import analysis, auth, history, job_description, resume
from app.schemas.schemas import HealthResponse
from app.services.text_preprocessor import get_spacy_nlp

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("careerfit.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        seed_taxonomy_if_migrated()
    except Exception as exc:
        logger.warning("Could not seed taxonomy on startup (%s).", type(exc).__name__)
    yield


app = FastAPI(
    title="CareerFit AI – Authenticated 3D Resume & Job Description Matching Platform",
    description=(
        "Secure authenticated REST API for user registration, password reset, "
        "Argon2id/JWT sessions, and hybrid NLP/XGBoost/SHAP resume-to-job-description matching."
    ),
    version="2.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred while processing your request."},
    )


@app.api_route("/", methods=["GET", "HEAD"], tags=["System"])
def root() -> dict:
    return {
        "service": settings.app_name,
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    db_ok = check_db_health()
    if settings.low_memory_mode:
        return HealthResponse(
            status="ok" if db_ok else "degraded",
            database_connected=db_ok,
            spacy_model_loaded=False,
            embedding_model_loaded=False,
            ml_model_loaded=has_ml_artifacts(),
            llm_configured=bool(settings.llm_api_key.strip()),
        )
    _, spacy_loaded = get_spacy_nlp(settings.spacy_model)
    emb_loaded = is_embedding_model_ready()
    ml_loaded = is_ml_model_ready()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database_connected=db_ok,
        spacy_model_loaded=spacy_loaded,
        embedding_model_loaded=emb_loaded,
        ml_model_loaded=ml_loaded,
        llm_configured=bool(settings.llm_api_key.strip()),
    )


@app.get("/health/database", tags=["System"])
def database_health_check() -> JSONResponse:
    result = get_database_health_status()
    http_status = 200 if result.get("status") == "ok" else 503
    return JSONResponse(status_code=http_status, content=result)


app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(resume.router)
app.include_router(job_description.router)
app.include_router(history.router)
