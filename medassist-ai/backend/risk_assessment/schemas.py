from datetime import datetime, timezone
from pydantic import BaseModel, Field, field_validator


class SymptomDetail(BaseModel):
    """Optional extra information about ONE symptom of the saved assessment. null/absent = not provided (never 'none' or 0)."""
    name: str = Field(min_length=1, max_length=64)
    intensity: int | None = Field(default=None, strict=True, ge=1, le=10)
    duration_days: int | None = Field(default=None, strict=True, ge=0, le=3650)


class RiskAssessmentCreate(BaseModel):
    symptom_assessment_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:-]+$")
    symptom_details: list[SymptomDetail] = Field(default_factory=list, max_length=50)

    @field_validator("symptom_assessment_id")
    @classmethod
    def no_dots_path(cls, v):
        if ".." in v:
            raise ValueError("invalid id")
        return v


class Factor(BaseModel):
    key: str; label: str; weight: int; value: float; contribution: float; rationale: str


class Unavailable(BaseModel):
    key: str; label: str; reason: str


class EmergencyReason(BaseModel):
    rule_id: str; label: str; symptom: str; basis: str


class RiskAssessmentOut(BaseModel):
    assessment_id: str
    symptom_assessment_id: str
    prediction_reference_id: str | None
    severity_level: str
    risk_score: int | None
    risk_category: str
    emergency_flag: bool
    emergency_reasons: list[EmergencyReason]
    risk_factors: list[Factor]
    unavailable_factors: list[Unavailable]
    explanation: str
    guidance: list[str]
    prediction_status: str
    prediction_summary: dict | None
    assessment_status: str
    methodology_version: str
    validation_status: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def utc(cls, v):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


class HistoryPage(BaseModel):
    items: list[RiskAssessmentOut]; total: int; limit: int; offset: int


class ExplanationOut(BaseModel):
    assessment_id: str; explanation: str; guidance: list[str]; risk_factors: list[Factor]
    unavailable_factors: list[Unavailable]; methodology_version: str; validation_status: str; disclaimer: str
