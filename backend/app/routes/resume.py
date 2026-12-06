"""Protected REST endpoints for uploading, listing, inspecting, and deleting user resumes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.connection import get_db
from app.models.models import User
from app.schemas.schemas import ResumeDetail
from app.services.analysis_service import build_resume_detail
from app.services.history_service import delete_resume, get_resume_detail, list_resumes
from app.services.repositories import create_resume_record
from app.services.resume_parser import ResumeValidationError, parse_resume_file
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/v1/resumes", tags=["Resumes"])


@router.post("", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED, summary="Upload and parse a resume")
async def upload_resume(
    resume_file: UploadFile = File(..., description="Uploaded PDF or DOCX resume"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetail:
    try:
        settings = get_settings()
        file_bytes = await resume_file.read(settings.max_resume_size_bytes + 1)
        filename = resume_file.filename or "resume"
        parsed = parse_resume_file(filename, file_bytes, settings.max_resume_size_bytes)
        record = create_resume_record(db, parsed_resume=parsed, user_id=current_user.id)
        db.commit()
        db.refresh(record)
        return build_resume_detail(record)
    except ResumeValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=list[ResumeDetail], summary="List saved resumes for authenticated user")
def get_saved_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ResumeDetail]:
    return list_resumes(db, user_id=current_user.id)


@router.get("/{resume_id}", response_model=ResumeDetail, summary="Get saved resume details")
def get_saved_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetail:
    try:
        return get_resume_detail(db, resume_id, user_id=current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a saved resume and its analyses")
def remove_saved_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_resume(db, resume_id, user_id=current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
