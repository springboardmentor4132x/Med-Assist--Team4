from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class RecommendationGenerateRequest(BaseModel):
    risk_assessment_id: Optional[str] = Field(default=None, min_length=1, max_length=36)
    symptom_assessment_id: Optional[str] = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def require_at_least_one_id(self):
        if not self.risk_assessment_id and not self.symptom_assessment_id:
            raise ValueError("Provide either risk_assessment_id (preferred) or symptom_assessment_id.")
        return self


class RecommendationItemOut(BaseModel):
    recommendation_id: Optional[int] = None
    category: str
    sub_category: Optional[str] = None
    text: str
    source: str


class StructuredRecommendationsOut(BaseModel):
    healthcare_recommendations: list[RecommendationItemOut]
    preventive_care: list[RecommendationItemOut]
    lifestyle_advice: list[RecommendationItemOut]
    follow_up_guidance: list[RecommendationItemOut]


class RecommendationResponseOut(BaseModel):
    id: str
    user_id: int
    symptom_assessment_id: str
    risk_assessment_id: str
    primary_condition: Optional[str]
    condition_group: str
    prediction_uncertain: bool
    uncertainty_note: Optional[str]
    emergency_priority: bool
    risk_category: str
    severity_level: str
    risk_score: Optional[int]
    prediction_status: str
    top_predictions: list[dict]
    recommendations: StructuredRecommendationsOut
    medical_disclaimer: str
    engine_version: str
    generated_at: datetime

    @field_validator("generated_at")
    @classmethod
    def ensure_utc(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


class RecommendationHistoryPage(BaseModel):
    items: list[RecommendationResponseOut]
    total: int
    limit: int
    offset: int