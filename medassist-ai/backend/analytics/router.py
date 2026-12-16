from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_roles
from app.models import User
from . import service
from .schemas import (
    AnalyticsSummaryOut,
    DiseaseDistributionOut,
    HealthcareInsightsOut,
    SymptomTrendsOut,
    SystemPerformanceOut,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryOut)
def summary(
    period: str = Query("30d"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.get_summary(db, user, period, start_date, end_date)


@router.get("/disease-distribution", response_model=DiseaseDistributionOut)
def disease_distribution(
    period: str = Query("30d"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.get_disease_distribution(db, user, period, start_date, end_date)


@router.get("/symptom-trends", response_model=SymptomTrendsOut)
def symptom_trends(
    period: str = Query("30d"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    granularity: str = Query("month"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.get_symptom_trends(db, user, period, start_date, end_date, granularity)


@router.get("/healthcare-insights", response_model=HealthcareInsightsOut)
def healthcare_insights(
    period: str = Query("30d"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.get_healthcare_insights(db, user, period, start_date, end_date)


@router.get("/system-performance", response_model=SystemPerformanceOut)
def system_performance(
    period: str = Query("30d"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    granularity: str = Query("day"),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    return service.get_system_performance(db, period, start_date, end_date, granularity)
