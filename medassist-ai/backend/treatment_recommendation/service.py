import logging
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import MedicalRecord
from risk_assessment.models import RiskAssessment
from . import engine
from .knowledge_base import ensure_seeded
from .models import RecommendationBundle, UserRecommendation
from .schemas import RecommendationResponseOut, StructuredRecommendationsOut

log = logging.getLogger("treatment_recommendation")


class NotFound(Exception):
    pass


class NoCompletedRiskAssessment(Exception):
    pass


def _resolve_risk_assessment(
    db: Session,
    user_id: int,
    risk_assessment_id: str | None,
    symptom_assessment_id: str | None,
) -> RiskAssessment:
    """Resolve and verify ownership of the target Module 4 RiskAssessment without re-running Modules 3 or 4."""
    if risk_assessment_id:
        row = db.get(RiskAssessment, risk_assessment_id)
        if row is None or row.user_id != user_id:
            raise NotFound("Risk assessment not found.")
        return row

    if symptom_assessment_id:
        q = (
            select(RiskAssessment)
            .where(
                RiskAssessment.user_id == user_id,
                RiskAssessment.symptom_assessment_id == str(symptom_assessment_id),
            )
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        )
        row = db.execute(q).scalar_one_or_none()
        if row is None:
            raise NoCompletedRiskAssessment(
                "No completed Risk Assessment was found for this Symptom Assessment. "
                "Please run Module 4 (Risk Assessment) first."
            )
        return row

    raise NotFound("Assessment identifier is required.")


def _active_medical_history(db: Session, user_id: int) -> list[dict]:
    q = select(MedicalRecord).where(
        MedicalRecord.patient_id == user_id,
        MedicalRecord.status.in_(["active", "chronic"]),
    )
    records = db.execute(q).scalars().all()
    return [
        {"title": r.title, "record_type": r.record_type, "status": r.status}
        for r in records
    ]


def generate_or_get(
    db: Session,
    user_id: int,
    risk_assessment_id: str | None = None,
    symptom_assessment_id: str | None = None,
) -> tuple[RecommendationBundle, RiskAssessment, bool]:
    """Generate recommendations for a completed Risk Assessment, or return the existing bundle if already created."""
    ensure_seeded(db)

    risk_row = _resolve_risk_assessment(db, user_id, risk_assessment_id, symptom_assessment_id)

    # Deduplication check: never create duplicate recommendation bundles for the same risk assessment
    existing = db.execute(
        select(RecommendationBundle).where(
            RecommendationBundle.user_id == user_id,
            RecommendationBundle.risk_assessment_id == risk_row.assessment_id,
        )
    ).scalar_one_or_none()

    if existing is not None:
        return existing, risk_row, False

    history_items = _active_medical_history(db, user_id)
    out = engine.generate(db, risk_row, history_items)

    bundle = RecommendationBundle(
        user_id=user_id,
        symptom_assessment_id=str(risk_row.symptom_assessment_id),
        risk_assessment_id=risk_row.assessment_id,
        primary_condition=out.primary_condition,
        condition_group=out.condition_group,
        prediction_uncertain=out.prediction_uncertain,
        uncertainty_note=out.uncertainty_note,
        emergency_priority=out.emergency_priority,
        risk_category=risk_row.risk_category,
        structured_recommendations=out.structured,
        engine_version=engine.ENGINE_VERSION,
    )
    db.add(bundle)

    try:
        db.flush()  # obtain bundle.id before inserting child links
        for kb_id in out.matched_kb_ids:
            db.add(
                UserRecommendation(
                    user_id=user_id,
                    assessment_id=risk_row.assessment_id,
                    bundle_id=bundle.id,
                    recommendation_id=kb_id,
                )
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.execute(
            select(RecommendationBundle).where(
                RecommendationBundle.user_id == user_id,
                RecommendationBundle.risk_assessment_id == risk_row.assessment_id,
            )
        ).scalar_one()
        return existing, risk_row, False
    except Exception:
        db.rollback()
        raise

    db.refresh(bundle)
    log.info(
        "recommendation bundle %s created for risk_assessment=%s (emergency=%s)",
        bundle.id,
        risk_row.assessment_id,
        bundle.emergency_priority,
    )
    return bundle, risk_row, True


def get_by_assessment_id(
    db: Session, user_id: int, assessment_id: str
) -> tuple[RecommendationBundle, RiskAssessment]:
    """Retrieve recommendations by either risk_assessment_id (UUID) or symptom_assessment_id (numeric string)."""
    bundle = db.execute(
        select(RecommendationBundle).where(
            RecommendationBundle.user_id == user_id,
            RecommendationBundle.risk_assessment_id == assessment_id,
        )
    ).scalar_one_or_none()

    if bundle is None:
        bundle = db.execute(
            select(RecommendationBundle)
            .where(
                RecommendationBundle.user_id == user_id,
                RecommendationBundle.symptom_assessment_id == str(assessment_id),
            )
            .order_by(RecommendationBundle.generated_at.desc())
            .limit(1)
        ).scalar_one_or_none()

    if bundle is None:
        raise NotFound("No recommendations found for this assessment.")

    risk_row = db.get(RiskAssessment, bundle.risk_assessment_id)
    if risk_row is None or risk_row.user_id != user_id:
        raise NotFound("Associated risk assessment not found.")

    return bundle, risk_row


def list_history(
    db: Session, user_id: int, limit: int = 20, offset: int = 0
) -> tuple[list[tuple[RecommendationBundle, RiskAssessment]], int]:
    q = select(RecommendationBundle).where(RecommendationBundle.user_id == user_id)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    bundles = (
        db.execute(
            q.order_by(RecommendationBundle.generated_at.desc()).limit(limit).offset(offset)
        )
        .scalars()
        .all()
    )

    pairs: list[tuple[RecommendationBundle, RiskAssessment]] = []
    for b in bundles:
        r = db.get(RiskAssessment, b.risk_assessment_id)
        if r is not None:
            pairs.append((b, r))
    return pairs, total


def to_out(bundle: RecommendationBundle, risk_row: RiskAssessment) -> RecommendationResponseOut:
    summary = risk_row.prediction_summary or {}
    top_predictions = summary.get("top") if isinstance(summary, dict) and isinstance(summary.get("top"), list) else []
    if bundle.emergency_priority:
        top_predictions = []

    return RecommendationResponseOut(
        id=bundle.id,
        user_id=bundle.user_id,
        symptom_assessment_id=bundle.symptom_assessment_id,
        risk_assessment_id=bundle.risk_assessment_id,
        primary_condition=bundle.primary_condition,
        condition_group=bundle.condition_group,
        prediction_uncertain=bundle.prediction_uncertain,
        uncertainty_note=bundle.uncertainty_note,
        emergency_priority=bundle.emergency_priority,
        risk_category=risk_row.risk_category,
        severity_level=risk_row.severity_level,
        risk_score=risk_row.risk_score,
        prediction_status=risk_row.prediction_status,
        top_predictions=top_predictions,
        recommendations=StructuredRecommendationsOut(**bundle.structured_recommendations),
        medical_disclaimer=engine.MEDICAL_DISCLAIMER,
        engine_version=bundle.engine_version,
        generated_at=bundle.generated_at,
    )