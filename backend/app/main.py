"""CareerFit AI FastAPI application entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.database import check_db_health, seed_taxonomy_if_migrated
from app.database.schemas import HealthResponse
from app.matching.semantic_matcher import is_embedding_model_ready
from app.ml.classifier import is_ml_model_ready
from app.routers import analysis, auth, history, job_description, resume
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
    title="CareerFit AI – Resume & Job Description Matching Analyzer",
    description=(
        "Personal job-seeker REST API for parsing resumes (PDF/DOCX) and job descriptions, "
        "performing hybrid NLP matching, and storing complete results in PostgreSQL."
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


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.exception("Database operation failed: %s", type(exc).__name__)
    return JSONResponse(
        status_code=503,
        content={"detail": "A database error occurred while processing your request. Please try again."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred while processing your request."},
    )


@app.get("/", tags=["System"])
def root() -> dict:
    return {
        "app": settings.app_name,
        "status": "running",
        "message": "CareerFit AI Backend API is running. Open the React web app at http://localhost:5173/ or API docs at /docs.",
        "frontend_url": "http://localhost:5173/",
        "docs_url": "/docs",
        "health_url": "/health",
    }


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    db_ok = check_db_health()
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


app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(resume.router)
app.include_router(job_description.router)
app.include_router(history.router)
