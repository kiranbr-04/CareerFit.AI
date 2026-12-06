"""Protected REST endpoints for parsing and listing user job descriptions."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.models import JobDescription, User
from app.schemas.schemas import JobDescriptionDetail
from app.services.analysis_service import build_jd_detail
from app.services.history_service import list_job_descriptions
from app.services.jd_parser import JobDescriptionValidationError, parse_job_description
from app.services.repositories import create_jd_record
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/v1/job-descriptions", tags=["Job Descriptions"])


class JobDescriptionCreateRequest(BaseModel):
    raw_text: str = Field(..., min_length=30)
    job_title: Optional[str] = None


@router.post("", response_model=JobDescriptionDetail, status_code=status.HTTP_201_CREATED, summary="Parse and save a job description")
def create_job_description(
    payload: JobDescriptionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobDescriptionDetail:
    try:
        parsed = parse_job_description(payload.raw_text, payload.job_title)
        record = create_jd_record(db, parsed_jd=parsed, user_id=current_user.id)
        db.commit()
        db.refresh(record)
        return build_jd_detail(record)
    except JobDescriptionValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=list[JobDescriptionDetail], summary="List saved job descriptions")
def get_job_descriptions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobDescriptionDetail]:
    return list_job_descriptions(db, user_id=current_user.id)


@router.get("/{jd_id}", response_model=JobDescriptionDetail, summary="Get parsed job description by ID")
def get_job_description(
    jd_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobDescriptionDetail:
    record = db.get(JobDescription, jd_id)
    if record is None or record.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return build_jd_detail(record)


@router.delete("/{jd_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a saved job description")
def remove_job_description(
    jd_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    record = db.get(JobDescription, jd_id)
    if record is None or record.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    db.delete(record)
    db.commit()
