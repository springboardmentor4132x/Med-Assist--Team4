from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from . import pdf_generator, service
from .schemas import (
    HealthReportGenerateRequest,
    HealthReportHistoryPage,
    HealthReportOut,
    PatientHealthSummaryOut,
)

router = APIRouter(prefix="/api/health-reports", tags=["Health Reports"])


def _require_patient(user: User = Depends(get_current_user)) -> User:
    if user.role != "patient":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Health reports are available to patients for their own assessments.",
        )
    return user


@router.post("/generate", response_model=HealthReportOut, status_code=status.HTTP_201_CREATED)
def generate_health_report(
    body: HealthReportGenerateRequest,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    try:
        report, created = service.generate_or_get(
            db,
            user=user,
            risk_assessment_id=body.risk_assessment_id,
            symptom_assessment_id=body.symptom_assessment_id,
        )
    except service.NotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except service.MissingPrerequisite as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    if not created:
        response.status_code = status.HTTP_200_OK

    return service.to_out(report)


@router.get("", response_model=HealthReportHistoryPage)
def list_health_reports(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    items, total = service.list_reports(db, user.id, limit=limit, offset=offset)
    return HealthReportHistoryPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/summary", response_model=PatientHealthSummaryOut)
def patient_health_summary(
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    return service.get_patient_summary(db, user)


@router.get("/{report_id}", response_model=HealthReportOut)
def get_health_report(
    report_id: str = Path(min_length=1, max_length=36),
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    try:
        report = service.get_owned_report(db, user.id, report_id)
    except service.NotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return service.to_out(report)


@router.get("/{report_id}/download")
def download_health_report_pdf(
    report_id: str = Path(min_length=1, max_length=36),
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    try:
        report = service.get_owned_report(db, user.id, report_id)
    except service.NotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    pdf_bytes = pdf_generator.build_report_pdf(report)
    filename = f"MedAssist_Health_Report_{report.report_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )