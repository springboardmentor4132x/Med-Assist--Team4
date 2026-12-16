from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class HealthReportGenerateRequest(BaseModel):
    risk_assessment_id: Optional[str] = Field(default=None, min_length=1, max_length=36)
    symptom_assessment_id: Optional[str] = Field(default=None, min_length=1, max_length=64)

    @model_validator(mode="after")
    def validate_reference(self):
        if not self.risk_assessment_id and not self.symptom_assessment_id:
            raise ValueError("Provide either risk_assessment_id (preferred) or symptom_assessment_id.")
        return self


class PatientSectionOut(BaseModel):
    user_id: int
    full_name: str
    age: int
    gender: str
    blood_group: Optional[str] = None
    active_medical_history: list[dict] = Field(default_factory=list)


class SymptomAnalysisSectionOut(BaseModel):
    symptom_assessment_id: str
    submitted_at: Optional[str] = None
    validation_status: str
    selected_symptoms: list[str]
    symptom_details: list[dict] = Field(default_factory=list)


class DiseasePredictionSectionOut(BaseModel):
    prediction_status: str
    prediction_reference_id: Optional[str] = None
    model_version: Optional[str] = None
    score_type: Optional[str] = None
    predictions: list[dict] = Field(default_factory=list)
    used_symptoms: list[str] = Field(default_factory=list)
    ignored_symptoms: list[str] = Field(default_factory=list)
    limitation_note: str
    unavailable_reason: Optional[str] = None


class RiskAssessmentSectionOut(BaseModel):
    risk_assessment_id: str
    assessed_at: Optional[str] = None
    risk_category: str
    risk_score: Optional[int] = None
    severity_level: str
    assessment_status: str
    emergency_flag: bool
    emergency_reasons: list[dict] = Field(default_factory=list)
    contributing_factors: list[dict] = Field(default_factory=list)
    unavailable_factors: list[dict] = Field(default_factory=list)
    explanation: str
    guidance: list[str] = Field(default_factory=list)
    methodology_version: str


class TreatmentRecommendationsSectionOut(BaseModel):
    available: bool
    bundle_id: Optional[str] = None
    primary_condition: Optional[str] = None
    condition_group: Optional[str] = None
    prediction_uncertain: Optional[bool] = None
    uncertainty_note: Optional[str] = None
    emergency_priority: bool = False
    healthcare_recommendations: list[dict] = Field(default_factory=list)
    preventive_care: list[dict] = Field(default_factory=list)
    lifestyle_advice: list[dict] = Field(default_factory=list)
    follow_up_guidance: list[dict] = Field(default_factory=list)
    unavailable_reason: Optional[str] = None


class HealthReportOut(BaseModel):
    report_id: str
    user_id: int
    symptom_assessment_id: str
    risk_assessment_id: str
    recommendation_bundle_id: Optional[str] = None
    created_at: datetime
    patient_info: PatientSectionOut
    symptom_analysis: SymptomAnalysisSectionOut
    disease_prediction: DiseasePredictionSectionOut
    risk_assessment: RiskAssessmentSectionOut
    treatment_recommendations: TreatmentRecommendationsSectionOut
    disclaimer: str

    @field_validator("created_at")
    @classmethod
    def ensure_utc(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


class HealthReportListItem(BaseModel):
    report_id: str
    symptom_assessment_id: str
    risk_assessment_id: str
    risk_category: str
    severity_level: str
    primary_prediction: Optional[str] = None
    emergency_flag: bool = False
    has_recommendations: bool = False
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def ensure_utc(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


class HealthReportHistoryPage(BaseModel):
    items: list[HealthReportListItem]
    total: int
    limit: int
    offset: int


class PatientHealthSummaryOut(BaseModel):
    patient_name: str
    total_symptom_assessments: int
    total_risk_assessments: int
    total_recommendation_bundles: int
    total_health_reports: int
    latest_risk_category: Optional[str] = None
    latest_risk_date: Optional[str] = None
    recent_symptoms: list[str] = Field(default_factory=list)
    recent_predictions: list[str] = Field(default_factory=list)
    active_conditions: list[str] = Field(default_factory=list)