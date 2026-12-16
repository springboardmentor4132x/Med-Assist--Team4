import os
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from . import config, service, sources
from .prediction_client import DEFAULT_PATH, HttpPredictionProvider
from .svm_provider import SvmPredictionProvider
from .host import get_current_user, get_db
from .schemas import ExplanationOut, HistoryPage, RiskAssessmentCreate, RiskAssessmentOut

router = APIRouter(prefix="/v1/risk-assessments", tags=["risk-assessment"])
prediction_router = APIRouter(prefix="/v1/disease-predictions", tags=["disease-prediction"])


class DiseasePredictionIn(BaseModel):
    symptom_assessment_id: str = Field(min_length=1, max_length=64)


def get_symptom_source(db: Session = Depends(get_db)):
    return sources.FixtureSymptomSource() if sources.fixtures_enabled() else sources.SqlSymptomSource(db)


def get_prediction_provider(request: Request, symptom_source=Depends(get_symptom_source)):
    """Dev fixtures (only if RISK_ENABLE_FIXTURES=1) > a remote Module 3 over HTTP (only if MODULE3_URL is set) >
    the saved SVM model run in-process (default). The SVM provider never raises on a missing model: it reports 'unavailable'."""
    if sources.fixtures_enabled():
        return sources.FixturePredictionProvider()
    url = os.getenv("MODULE3_URL")
    if url:
        try:
            timeout = float(os.getenv("MODULE3_TIMEOUT", "3"))
        except ValueError:
            timeout = 3.0
        return HttpPredictionProvider(url, os.getenv("MODULE3_PATH", DEFAULT_PATH), timeout, request.headers.get("authorization"))
    return SvmPredictionProvider(symptom_source)


def get_history_source():
    return sources.SqlHistorySource()


def patient(user=Depends(get_current_user)):
    if user.role != "patient":
        raise HTTPException(403, "Risk assessments are available to patients for their own records.")
    return user


@router.post("", response_model=RiskAssessmentOut, status_code=201)
def create(body: RiskAssessmentCreate, response: Response, db: Session = Depends(get_db), user=Depends(patient),
           symptom_source=Depends(get_symptom_source), provider=Depends(get_prediction_provider), history_source=Depends(get_history_source)):
    try:
        row, created = service.create(db, user.id, body.symptom_assessment_id, symptom_source, provider, history_source,
                                      body.symptom_details)
    except service.NotFound:
        raise HTTPException(404, "Symptom assessment not found")
    except service.InvalidDetails as e:
        raise HTTPException(422, str(e))
    except sources.ModuleNotConfigured as e:
        raise HTTPException(503, str(e))
    if not created:
        response.status_code = 200
    return service.to_out(row)


@router.get("/me", response_model=HistoryPage)
def mine(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db), user=Depends(patient)):
    rows, total = service.history(db, user.id, limit, offset)
    return HistoryPage(items=[service.to_out(r) for r in rows], total=total, limit=limit, offset=offset)


@router.get("/dev/fixtures")
def dev_fixtures(user=Depends(patient)):
    if not sources.fixtures_enabled():
        raise HTTPException(404, "Not found")
    return [{"id": k, "label": v[0]} for k, v in sources.FIXTURES.items()]


def _owned(db, user, assessment_id):
    try:
        return service.get_owned(db, user.id, assessment_id)
    except service.NotFound:
        raise HTTPException(404, "Assessment not found")


@router.get("/{assessment_id}", response_model=RiskAssessmentOut)
def get_one(assessment_id: str = Path(max_length=36), db: Session = Depends(get_db), user=Depends(patient)):
    return service.to_out(_owned(db, user, assessment_id))


@router.get("/{assessment_id}/explanation", response_model=ExplanationOut)
def explanation(assessment_id: str = Path(max_length=36), db: Session = Depends(get_db), user=Depends(patient)):
    o = service.to_out(_owned(db, user, assessment_id))
    return ExplanationOut(assessment_id=o.assessment_id, explanation=o.explanation, guidance=o.guidance, risk_factors=o.risk_factors,
                          unavailable_factors=o.unavailable_factors, methodology_version=o.methodology_version,
                          validation_status=o.validation_status, disclaimer=config.DISCLAIMER)


@prediction_router.post("")
def predict_disease(
    body: DiseasePredictionIn,
    user=Depends(patient),
    symptom_source=Depends(get_symptom_source),
    provider=Depends(get_prediction_provider),
):
    sa = symptom_source.get(user.id, body.symptom_assessment_id)
    if sa is None:
        raise HTTPException(404, "Symptom assessment not found")
    try:
        raw = provider.fetch(user.id, body.symptom_assessment_id)
    except Exception as exc:
        return {
            "status": "unavailable",
            "symptom_assessment_id": body.symptom_assessment_id,
            "predictions": [],
            "used_symptoms": [],
            "ignored_symptoms": [s.name for s in sa.symptoms],
            "error": str(exc) or "Disease prediction is currently unavailable.",
            "disclaimer": config.DISCLAIMER,
        }
    if not raw:
        return {
            "status": "unavailable",
            "symptom_assessment_id": body.symptom_assessment_id,
            "predictions": [],
            "used_symptoms": [],
            "ignored_symptoms": [s.name for s in sa.symptoms],
            "error": "Disease prediction is currently unavailable.",
            "disclaimer": config.DISCLAIMER,
        }
    return {
        "status": "available",
        "prediction_id": raw.get("prediction_id"),
        "symptom_assessment_id": body.symptom_assessment_id,
        "model_version": raw.get("model_version"),
        "score_type": raw.get("score_type", "svm_decision_function"),
        "predictions": raw.get("predictions", []),
        "used_symptoms": raw.get("used_symptoms", []),
        "ignored_symptoms": raw.get("ignored_symptoms", []),
        "disclaimer": config.DISCLAIMER,
    }