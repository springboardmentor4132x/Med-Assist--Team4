from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from app.db.base import get_db
from app.schemas.symptom import SymptomOut, AssessmentCreate, AssessmentOut
from app.services.symptom_service import get_symptoms, create_assessment, get_assessments, get_correlations
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/symptoms", tags=["Symptoms"])


@router.get("/", response_model=List[SymptomOut])
def list_symptoms(search: str = Query(default=""), db: Session = Depends(get_db)):
    return get_symptoms(db, search)


@router.get("/correlations/{symptom_name}")
def symptom_correlations(symptom_name: str):
    return get_correlations(symptom_name)


@router.post("/assessments", response_model=AssessmentOut, status_code=201)
def submit_assessment(data: AssessmentCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return create_assessment(db, current_user.id, data)


@router.get("/assessments", response_model=List[AssessmentOut])
def list_assessments(skip: int = 0, limit: int = 20, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_assessments(db, current_user.id, skip, limit)
