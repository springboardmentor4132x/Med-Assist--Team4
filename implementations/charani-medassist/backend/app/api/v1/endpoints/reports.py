from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from typing import List
from app.db.base import get_db
from app.schemas.report import ReportOut
from app.services.report_service import generate_report, get_reports, get_report
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/reports", tags=["Health Reports"])


@router.post("/generate", response_model=ReportOut, status_code=201)
def create_report(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return generate_report(db, current_user.id)


@router.get("/", response_model=List[ReportOut])
def list_reports(skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_reports(db, current_user.id, skip, limit)


@router.get("/{report_id}", response_model=ReportOut)
def get_single_report(report_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_report(db, report_id, current_user.id)


@router.get("/{report_id}/download")
def download_pdf(report_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = get_report(db, report_id, current_user.id)
    if not report.pdf_data:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="PDF not available for this report")
    return Response(
        content=report.pdf_data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="report_{report_id}.pdf"'},
    )
