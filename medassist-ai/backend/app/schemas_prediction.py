from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    fever: bool = False
    cough: bool = False
    fatigue: bool = False
    difficulty_breathing: bool = False
    blood_pressure: Literal["Low", "Normal", "High"] = "Normal"
    cholesterol_level: Literal["Low", "Normal", "High"] = "Normal"
    # Optional overrides; if omitted, pulled from Module 2 patient context
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Optional[str] = None


class DiseaseProbability(BaseModel):
    rank: int
    disease: str
    probability: float


class ConfidenceSummary(BaseModel):
    top_probability: float
    margin_top1_top2: float
    normalized_entropy: float
    confidence_level: Literal["Low", "Moderate", "High"]


class PredictionResponse(BaseModel):
    algorithm: str
    predictions: List[DiseaseProbability]
    confidence: ConfidenceSummary
    patient_context_used: dict
    disclaimer: str
