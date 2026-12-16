from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from . import service
from .schemas import (
    RecommendationGenerateRequest,
    RecommendationHistoryPage,
    RecommendationResponseOut,
)

router = APIRouter(prefix="/api/recommendations", tags=["Treatment Recommendation"])


def _require_patient(user: User = Depends(get_current_user)) -> User:
    if user.role != "patient":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Treatment recommendations are available to patients for their own assessments.",
        )
    return user


@router.post("/generate", response_model=RecommendationResponseOut, status_code=status.HTTP_201_CREATED)
def generate_recommendations(
    body: RecommendationGenerateRequest,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    try:
        bundle, risk_row, created = service.generate_or_get(
            db,
            user_id=user.id,
            risk_assessment_id=body.risk_assessment_id,
            symptom_assessment_id=body.symptom_assessment_id,
        )
    except service.NotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except service.NoCompletedRiskAssessment as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    if not created:
        response.status_code = status.HTTP_200_OK

    return service.to_out(bundle, risk_row)


@router.get("/history", response_model=RecommendationHistoryPage)
def recommendation_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    pairs, total = service.list_history(db, user.id, limit=limit, offset=offset)
    return RecommendationHistoryPage(
        items=[service.to_out(b, r) for b, r in pairs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{assessment_id}", response_model=RecommendationResponseOut)
def get_recommendations(
    assessment_id: str = Path(min_length=1, max_length=64),
    db: Session = Depends(get_db),
    user: User = Depends(_require_patient),
):
    try:
        bundle, risk_row = service.get_by_assessment_id(db, user.id, assessment_id)
    except service.NotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return service.to_out(bundle, risk_row)