"""REST endpoints for creating, listing, inspecting, and deleting job descriptions."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.database.models import User
from app.database.repositories import create_jd_record
from app.database.schemas import JobDescriptionDetail
from app.services.analysis_service import build_jd_detail
from app.services.auth_service import get_current_user_optional, resolve_effective_owner_id
from app.services.history_service import (
    delete_job_description,
    get_job_description_detail,
    list_job_descriptions,
)
from app.services.jd_parser import JobDescriptionValidationError, parse_job_description

router = APIRouter(prefix="/api/v1/job-descriptions", tags=["Job Descriptions"])


class JobDescriptionCreateRequest(BaseModel):
    raw_text: str = Field(..., min_length=30)
    job_title: Optional[str] = None
    company_name: Optional[str] = None


@router.post("", response_model=JobDescriptionDetail, status_code=status.HTTP_201_CREATED, summary="Parse and save a job description")
def create_job_description(
    payload: JobDescriptionCreateRequest,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> JobDescriptionDetail:
    try:
        parsed = parse_job_description(payload.raw_text, payload.job_title)
        owner_id = resolve_effective_owner_id(db, current_user)
        record = create_jd_record(
            db,
            parsed_jd=parsed,
            user_id=owner_id,
            company_name=payload.company_name,
        )
        db.commit()
        db.refresh(record)
        return build_jd_detail(record)
    except JobDescriptionValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=list[JobDescriptionDetail], summary="List saved job descriptions")
def get_job_descriptions(
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> list[JobDescriptionDetail]:
    return list_job_descriptions(db, current_user=current_user)


@router.get("/{jd_id}", response_model=JobDescriptionDetail, summary="Get parsed job description by ID")
def get_job_description(
    jd_id: UUID,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> JobDescriptionDetail:
    try:
        return get_job_description_detail(db, jd_id, current_user=current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.delete("/{jd_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a saved job description and its analyses")
def remove_job_description(
    jd_id: UUID,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_job_description(db, jd_id, current_user=current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
