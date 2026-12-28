from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class RiskAssessmentCreate(BaseModel):
    assessment_id: Optional[int] = None
    symptoms: List[str]
    age: Optional[int] = None
    has_diabetes: bool = False
    has_hypertension: bool = False
    has_heart_disease: bool = False
    is_smoker: bool = False
    bmi: Optional[float] = None


class RiskAssessmentOut(BaseModel):
    id: int
    patient_id: int
    assessment_id: Optional[int] = None
    risk_score: float
    severity: str
    risk_factors: Optional[str] = None
    explanations: Optional[str] = None
    is_emergency: bool
    emergency_message: Optional[str] = None
    created_at: datetime
    disclaimer: str = (
        "This risk assessment is a decision-support tool, not a medical diagnosis. "
        "Seek immediate medical attention if experiencing severe symptoms."
    )

    model_config = {"from_attributes": True}


class RecommendationOut(BaseModel):
    id: int
    risk_assessment_id: int
    patient_id: int
    recommendations: str
    lifestyle_tips: Optional[str] = None
    warnings: Optional[str] = None
    general_guidance: Optional[str] = None
    disclaimer: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
