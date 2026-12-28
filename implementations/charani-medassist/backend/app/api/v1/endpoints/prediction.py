from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.db.base import get_db
from app.schemas.prediction import PredictionRequest, PredictionOut
from app.services.prediction_service import predict_disease, save_prediction
from app.services.symptom_service import create_assessment
from app.schemas.symptom import AssessmentCreate
from app.core.deps import get_current_user
from app.models.user import User
from app.models.prediction import DiseasePrediction

router = APIRouter(prefix="/predictions", tags=["Disease Prediction"])


@router.post("/predict", response_model=PredictionOut)
def run_prediction(data: PredictionRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Submit symptoms and receive an SVM-based disease prediction."""
    # Create a symptom assessment record
    assessment = create_assessment(db, current_user.id, AssessmentCreate(symptom_names=data.symptoms))
    result = predict_disease(data.symptoms)
    prediction = save_prediction(db, assessment.id, result)
    return PredictionOut.model_validate(prediction)


@router.get("/history", response_model=List[PredictionOut])
def prediction_history(skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List past predictions for the current user."""
    from app.models.symptom import SymptomAssessment
    assessment_ids = [
        a.id for a in db.query(SymptomAssessment).filter(SymptomAssessment.patient_id == current_user.id).all()
    ]
    return (
        db.query(DiseasePrediction)
        .filter(DiseasePrediction.assessment_id.in_(assessment_ids))
        .order_by(DiseasePrediction.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
