from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas_prediction import PredictionRequest, PredictionResponse
from app.services.history_context import get_patient_medical_context
from app.services.prediction_service import predict_diseases

router = APIRouter(prefix="/api/predict", tags=["Disease Prediction"])


@router.post("", response_model=PredictionResponse)
def predict_disease(
    payload: PredictionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    medical_context = get_patient_medical_context(db, user)
    return predict_diseases(payload.model_dump(), medical_context, top_k=3)
