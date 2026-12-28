from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.db.base import get_db
from app.schemas.risk import RiskAssessmentCreate, RiskAssessmentOut, RecommendationOut
from app.services.risk_service import (
    create_risk_assessment, get_risk_assessments, get_risk_assessment,
    get_recommendations, get_recommendation_for_assessment,
)
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/risk", tags=["Risk Assessment"])


@router.post("/assess", response_model=RiskAssessmentOut, status_code=201)
def assess_risk(data: RiskAssessmentCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new risk assessment with auto-generated recommendations."""
    return create_risk_assessment(db, current_user.id, data)


@router.get("/assessments", response_model=List[RiskAssessmentOut])
def list_risk_assessments(skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_risk_assessments(db, current_user.id, skip, limit)


@router.get("/assessments/{ra_id}", response_model=RiskAssessmentOut)
def get_single_risk_assessment(ra_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_risk_assessment(db, ra_id, current_user.id)


@router.get("/recommendations", response_model=List[RecommendationOut])
def list_recommendations(skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_recommendations(db, current_user.id, skip, limit)


@router.get("/recommendations/{ra_id}", response_model=RecommendationOut)
def get_recommendation(ra_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_recommendation_for_assessment(db, ra_id, current_user.id)
