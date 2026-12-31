from typing import Optional
from pydantic import BaseModel


class DateRangeOut(BaseModel):
    period: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class AnalyticsSummaryOut(BaseModel):
    scope: str
    date_range: DateRangeOut
    total_users: Optional[int] = None
    authorized_patients: Optional[int] = None
    total_symptom_assessments: int
    total_disease_predictions: int
    total_risk_assessments: int
    total_health_reports: int
    most_frequent_symptom: Optional[str] = None


class DiseaseCountItem(BaseModel):
    disease: str
    count: int
    percentage: float


class ScoreRangeItem(BaseModel):
    label: str
    count: int


class DiseaseDistributionOut(BaseModel):
    scope: str
    date_range: DateRangeOut
    total_predictions: int
    score_type: Optional[str] = None
    items: list[DiseaseCountItem]
    score_ranges: list[ScoreRangeItem]
    disclaimer: str


class SymptomCountItem(BaseModel):
    symptom: str
    count: int
    percentage: float


class SymptomTrendPoint(BaseModel):
    bucket: str
    total_assessments: int
    symptom_counts: dict[str, int]


class SymptomCombinationItem(BaseModel):
    symptoms: list[str]
    count: int


class SymptomTrendsOut(BaseModel):
    scope: str
    date_range: DateRangeOut
    granularity: str
    total_assessments: int
    top_symptoms: list[SymptomCountItem]
    tracked_symptoms: list[str]
    time_series: list[SymptomTrendPoint]
    top_combinations: list[SymptomCombinationItem]
    disclaimer: str


class CategoryCountItem(BaseModel):
    category: str
    count: int
    percentage: float


class ModuleFunnelItem(BaseModel):
    stage: str
    count: int


class HealthcareInsightsOut(BaseModel):
    scope: str
    date_range: DateRangeOut
    total_risk_assessments: int
    emergency_count: int
    emergency_rate_pct: float
    risk_distribution: list[CategoryCountItem]
    severity_distribution: list[CategoryCountItem]
    module_funnel: list[ModuleFunnelItem]
    patterns: list[str]
    disclaimer: str


class EndpointPerformanceItem(BaseModel):
    method: str
    path: str
    count: int
    avg_ms: float
    p95_ms: float
    max_ms: float
    error_count: int


class LatencyPoint(BaseModel):
    bucket: str
    request_count: int
    avg_ms: float
    error_count: int


class SystemPerformanceOut(BaseModel):
    date_range: DateRangeOut
    total_requests: int
    error_count: int
    error_rate_pct: float
    avg_response_ms: float
    p95_response_ms: float
    max_response_ms: float
    slowest_endpoints: list[EndpointPerformanceItem]
    latency_over_time: list[LatencyPoint]
