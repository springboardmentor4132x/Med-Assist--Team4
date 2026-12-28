from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SymptomOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    severity_weight: int

    model_config = {"from_attributes": True}


class AssessmentCreate(BaseModel):
    symptom_names: List[str]
    assessment_notes: Optional[str] = None


class AssessmentOut(BaseModel):
    id: int
    patient_id: int
    symptoms_reported: str
    assessment_notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
