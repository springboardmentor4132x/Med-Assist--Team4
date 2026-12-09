import hashlib, json, logging
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import config, emergency, engine
from .models import RiskAssessment
from .prediction_adapter import normalize
from .prediction_client import PredictionServiceError
from .schemas import RiskAssessmentOut
from .types import PredictionResult, Symptom, SymptomAssessment, norm

log = logging.getLogger("risk_assessment")  # log ids only, never health data


class NotFound(Exception):
    pass


class InvalidDetails(Exception):
    """Submitted symptom details do not match the saved assessment. The message is safe to show."""


def apply_details(sa: SymptomAssessment, details) -> SymptomAssessment:
    """Overlay the patient's optional intensity/duration onto the SAVED symptoms. Details may only refer to symptoms that
    are in the saved assessment (each at most once); a blank value keeps whatever is already known, it never erases it."""
    if not details:
        return sa
    saved = {norm(s.name): s for s in sa.symptoms}
    seen: set[str] = set()
    for d in details:
        k = norm(d.name)
        if k not in saved:
            raise InvalidDetails(f"'{d.name}' is not one of the symptoms saved in this assessment.")
        if k in seen:
            raise InvalidDetails(f"Details for '{d.name}' were sent more than once.")
        seen.add(k)
        cur = saved[k]
        saved[k] = Symptom(cur.name, d.intensity if d.intensity is not None else cur.intensity,
                           d.duration_days if d.duration_days is not None else cur.duration_days)
    return SymptomAssessment(sa.id, sa.user_id, tuple(saved[norm(s.name)] for s in sa.symptoms))


def _fingerprint(sa, history, pred: PredictionResult) -> str:
    payload = {"sa": sa.id, "symptoms": [(s.name, s.intensity, s.duration_days) for s in sa.symptoms],
               "history": sorted((h.name, h.category, h.status) for h in history),
               "pred": pred.prediction.prediction_id if pred.prediction else pred.status, "m": config.METHODOLOGY_VERSION}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _prediction(provider, user_id: int, sa_id: str) -> PredictionResult:
    """Ask Module 3; ANY failure becomes 'unavailable' (with a safe reason). Never raises."""
    try:
        return normalize(provider.fetch(user_id, sa_id), sa_id)
    except PredictionServiceError as e:
        return PredictionResult("unavailable", error=str(e))
    except Exception:
        log.warning("prediction provider failed for assessment %s", sa_id)
        return PredictionResult("unavailable", error="The prediction service could not be reached.")


def create(db: Session, user_id: int, sa_id: str, symptom_source, prediction_provider, history_source, details=()):
    """Returns (row, created). Identical inputs return the existing row instead of creating a duplicate."""
    sa = symptom_source.get(user_id, sa_id)           # ownership enforced by the source; same 404 for "missing" and "not yours"
    if sa is None:
        raise NotFound()
    sa = apply_details(sa, details)                   # validated against the saved symptoms; raises InvalidDetails
    history = history_source.get(db, user_id)         # read-only; None = unknown
    if emergency.detect(sa.symptoms)[0]:              # an emergency warning must never wait on (or depend on) Module 3
        pred = PredictionResult("unavailable", error="Skipped so that the emergency warning is not delayed.")
    else:
        pred = _prediction(prediction_provider, user_id, sa_id)
    out = engine.assess(sa, history, pred)
    fp = _fingerprint(sa, history or [], pred)
    find = lambda: db.scalar(select(RiskAssessment).where(RiskAssessment.user_id == user_id, RiskAssessment.input_fingerprint == fp))
    if (existing := find()):
        return existing, False
    row = RiskAssessment(
        user_id=user_id, symptom_assessment_id=sa_id, prediction_reference_id=pred.prediction.prediction_id if pred.prediction else None,
        severity_level=out.severity_level, risk_score=out.risk_score, risk_category=out.risk_category, emergency_flag=out.emergency_flag,
        emergency_reasons=out.emergency_reasons, risk_factors={"contributing": out.contributing, "unavailable": out.unavailable},
        explanation=out.explanation, guidance=out.guidance, prediction_status=out.prediction_status,
        prediction_summary=out.prediction_summary, assessment_status=out.assessment_status,
        methodology_version=out.methodology_version, input_fingerprint=fp)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:            # concurrent identical request won the race
        db.rollback()
        return find(), False
    except Exception:
        db.rollback(); raise
    db.refresh(row)
    log.info("risk assessment %s created (category=%s emergency=%s)", row.assessment_id, row.risk_category, row.emergency_flag)
    return row, True


def get_owned(db: Session, user_id: int, assessment_id: str) -> RiskAssessment:
    row = db.get(RiskAssessment, assessment_id)
    if not row or row.user_id != user_id:
        raise NotFound()
    return row


def history(db: Session, user_id: int, limit: int, offset: int):
    q = select(RiskAssessment).where(RiskAssessment.user_id == user_id)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    return db.scalars(q.order_by(RiskAssessment.created_at.desc()).limit(limit).offset(offset)).all(), total


def to_out(r: RiskAssessment) -> RiskAssessmentOut:
    return RiskAssessmentOut(
        assessment_id=r.assessment_id, symptom_assessment_id=r.symptom_assessment_id, prediction_reference_id=r.prediction_reference_id,
        severity_level=r.severity_level, risk_score=r.risk_score, risk_category=r.risk_category, emergency_flag=r.emergency_flag,
        emergency_reasons=r.emergency_reasons, risk_factors=r.risk_factors["contributing"], unavailable_factors=r.risk_factors["unavailable"],
        explanation=r.explanation, guidance=r.guidance, prediction_status=r.prediction_status, prediction_summary=r.prediction_summary,
        assessment_status=r.assessment_status, methodology_version=r.methodology_version,
        validation_status=config.VALIDATION_STATUS, created_at=r.created_at)
