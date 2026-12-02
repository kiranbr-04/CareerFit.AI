"""REST endpoints for viewing, comparing, exporting PDFs, and deleting saved analysis history."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.database.models import User
from app.database.schemas import (
    AnalysisCompareRequest,
    AnalysisCompareResponse,
    AnalysisHistoryItem,
    AnalysisResultResponse,
)
from app.services.auth_service import get_current_user_optional
from app.services.history_service import (
    compare_analyses,
    delete_analysis,
    get_analysis_detail,
    list_analysis_history,
)
from app.services.pdf_extractor import generate_analysis_pdf_report

router = APIRouter(prefix="/api/v1/analyses", tags=["Analysis History"])


@router.get("", response_model=list[AnalysisHistoryItem], summary="List saved matching analyses")
def get_history(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> list[AnalysisHistoryItem]:
    return list_analysis_history(db, limit=limit, offset=offset, current_user=current_user)


@router.post("/compare", response_model=AnalysisCompareResponse, summary="Compare multiple saved analyses or resume versions")
def compare_saved_analyses(
    payload: AnalysisCompareRequest,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> AnalysisCompareResponse:
    try:
        return compare_analyses(db, payload.analysis_ids, current_user=current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.get("/{analysis_id}", response_model=AnalysisResultResponse, summary="Get full analysis report by ID")
def get_analysis_by_id(
    analysis_id: UUID,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> AnalysisResultResponse:
    try:
        return get_analysis_detail(db, analysis_id, current_user=current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.get("/{analysis_id}/report.pdf", summary="Download analysis report as PDF")
def download_analysis_pdf(
    analysis_id: UUID,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> Response:
    try:
        detail = get_analysis_detail(db, analysis_id, current_user=current_user)
        pdf_bytes = generate_analysis_pdf_report(detail.model_dump(mode="json"))
        safe_title = "".join(c if c.isalnum() or c in "-_" else "_" for c in detail.job_description.title)[:48]
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="CareerFit_{safe_title or "Report"}.pdf"'
            },
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a saved analysis report")
def delete_analysis_by_id(
    analysis_id: UUID,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_analysis(db, analysis_id, current_user=current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
