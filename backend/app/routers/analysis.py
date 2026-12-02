"""REST endpoints for resume-to-JD matching analysis, ML evaluation metrics, and taxonomy."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.database.models import User
from app.database.repositories import get_taxonomy_from_db
from app.database.schemas import AnalysisResultResponse
from app.ml.classifier import get_evaluation_metrics
from app.services.analysis_service import create_and_run_analysis, parse_weights_json
from app.services.auth_service import get_current_user_optional
from app.services.jd_parser import JobDescriptionValidationError
from app.services.resume_parser import ResumeValidationError

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


@router.post(
    "/analyze",
    response_model=AnalysisResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze a resume against a job description",
)
async def analyze_resume_and_jd(
    job_description: Optional[str] = Form(default=None, description="Full text of the target job description"),
    job_description_id: Optional[UUID] = Form(default=None, description="Existing stored job description ID to reuse"),
    job_title: Optional[str] = Form(default=None, description="Optional explicit job title override"),
    company_name: Optional[str] = Form(default=None, description="Optional target company name"),
    resume_id: Optional[UUID] = Form(default=None, description="Existing stored resume ID to reuse"),
    weights: Optional[str] = Form(default=None, description="Optional JSON object overriding scoring weights"),
    resume_file: Optional[UploadFile] = File(default=None, description="Uploaded PDF or DOCX resume"),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> AnalysisResultResponse:
    """
    Upload a PDF/DOCX resume (or reference a saved `resume_id`) and compare it
    against a pasted job description (or saved `job_description_id`), persisting
    complete results in PostgreSQL.
    """
    try:
        custom_weights = parse_weights_json(weights)
        file_bytes: Optional[bytes] = None
        filename: Optional[str] = None
        if resume_file is not None:
            settings = get_settings()
            file_bytes = await resume_file.read(settings.max_resume_size_bytes + 1)
            filename = resume_file.filename or "resume"

        return await create_and_run_analysis(
            db=db,
            job_description_text=job_description,
            job_description_id=job_description_id,
            job_title=job_title,
            company_name=company_name,
            resume_id=resume_id,
            filename=filename,
            file_bytes=file_bytes,
            custom_weights=custom_weights,
            current_user=current_user,
        )
    except (ResumeValidationError, JobDescriptionValidationError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.get("/ml/evaluation", summary="Get XGBoost requirement matcher test-set evaluation metrics")
def get_ml_evaluation() -> dict:
    return get_evaluation_metrics()


@router.get("/taxonomy", summary="List canonical skills and aliases stored in PostgreSQL")
def get_skill_taxonomy(db: Session = Depends(get_db)) -> list[dict]:
    skills = get_taxonomy_from_db(db)
    return [
        {
            "canonical_name": s.canonical_name,
            "category": s.category,
            "subcategory": s.subcategory,
            "aliases": [a.alias for a in s.aliases],
        }
        for s in skills
    ]
