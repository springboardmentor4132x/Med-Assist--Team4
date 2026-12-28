from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.services.analytics_service import (
    get_summary, get_disease_distribution, get_symptom_trends,
    get_risk_distribution, get_assessment_stats,
)
from app.core.deps import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary")
def analytics_summary(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_summary(db)


@router.get("/disease-distribution")
def disease_distribution(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_disease_distribution(db)


@router.get("/symptom-trends")
def symptom_trends(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_symptom_trends(db)


@router.get("/risk-distribution")
def risk_distribution(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_risk_distribution(db)


@router.get("/assessment-stats")
def assessment_stats(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return get_assessment_stats(db)
