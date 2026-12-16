import logging
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import MedicalRecord, SymptomAssessment, User
from risk_assessment.models import RiskAssessment
from treatment_recommendation.models import RecommendationBundle
from .models import HealthReport
from .schemas import (
    DiseasePredictionSectionOut,
    HealthReportListItem,
    HealthReportOut,
    PatientHealthSummaryOut,
    PatientSectionOut,
    RiskAssessmentSectionOut,
    SymptomAnalysisSectionOut,
    TreatmentRecommendationsSectionOut,
)

log = logging.getLogger("health_reports")

OFFICIAL_DISCLAIMER = (
    "This report is generated using preliminary decision-support information from MedAssist AI. "
    "It is not a medical diagnosis and does not replace professional medical evaluation."
)

SVM_LIMITATION_NOTE = (
    "The disease prediction model (LinearSVC) outputs uncalibrated decision scores used only for ranking "
    "symptom patterns from an educational dataset. These scores are NOT probabilities or confidence percentages "
    "and do NOT confirm a medical diagnosis."
)


class NotFound(Exception):
    pass


class MissingPrerequisite(Exception):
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
        row = db.execute(
            select(RiskAssessment)
            .where(
                RiskAssessment.user_id == user_id,
                RiskAssessment.symptom_assessment_id == str(symptom_assessment_id),
            )
            .order_by(RiskAssessment.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            raise MissingPrerequisite(
                "No completed Risk Assessment was found for this Symptom Assessment. "
                "Please complete Risk Assessment (Module 4) before generating a Health Report."
            )
        return row

    raise NotFound("Assessment identifier is required.")


def _build_snapshot(
    db: Session,
    user: User,
    risk_row: RiskAssessment,
    symptom_row: SymptomAssessment | None,
    rec_bundle: RecommendationBundle | None,
) -> dict:
    # Module 1: Active/chronic medical history
    records = (
        db.execute(
            select(MedicalRecord)
            .where(
                MedicalRecord.patient_id == user.id,
                MedicalRecord.status.in_(["active", "chronic"]),
            )
            .order_by(MedicalRecord.created_at.desc())
        )
        .scalars()
        .all()
    )
    active_history = [
        {
            "record_type": r.record_type,
            "title": r.title,
            "status": r.status,
            "diagnosed_on": r.diagnosed_on.isoformat() if r.diagnosed_on else None,
        }
        for r in records
    ]

    patient_section = {
        "user_id": user.id,
        "full_name": user.full_name,
        "age": user.age,
        "gender": user.gender,
        "blood_group": user.blood_group,
        "active_medical_history": active_history,
    }

    # Module 2: Symptom Analysis
    selected_symptoms = list(symptom_row.selected_symptoms) if symptom_row and symptom_row.selected_symptoms else []
    symptom_section = {
        "symptom_assessment_id": str(risk_row.symptom_assessment_id),
        "submitted_at": symptom_row.created_at.isoformat() if symptom_row and symptom_row.created_at else None,
        "validation_status": symptom_row.validation_status if symptom_row else "referenced",
        "selected_symptoms": selected_symptoms,
        "symptom_details": [],
    }

    # Module 3: Disease Prediction (embedded in RiskAssessment.prediction_summary)
    summary = risk_row.prediction_summary if isinstance(risk_row.prediction_summary, dict) else {}
    raw_top = summary.get("top") if isinstance(summary.get("top"), list) else []
    score_type = summary.get("score_type")

    sanitized_predictions = []
    if risk_row.prediction_status == "available" and not risk_row.emergency_flag:
        for item in raw_top:
            if not isinstance(item, dict):
                continue
            entry = {"disease": str(item.get("disease", "Unknown"))}
            if score_type == "probability" and isinstance(item.get("confidence"), (int, float)):
                entry["score_label"] = "Model confidence"
                entry["score_value"] = round(float(item["confidence"]), 4)
            elif isinstance(item.get("score"), (int, float)):
                entry["score_label"] = "SVM decision score"
                entry["score_value"] = round(float(item["score"]), 4)
            sanitized_predictions.append(entry)

    unavailable_pred_reason = None
    if risk_row.emergency_flag:
        unavailable_pred_reason = "Disease prediction was bypassed so emergency warning guidance took immediate priority."
    elif risk_row.prediction_status != "available" or not sanitized_predictions:
        unavailable_pred_reason = summary.get("error") or (
            f"Disease prediction status: {risk_row.prediction_status}. No validated prediction results were available."
        )

    prediction_section = {
        "prediction_status": risk_row.prediction_status,
        "prediction_reference_id": risk_row.prediction_reference_id,
        "model_version": summary.get("model_version"),
        "score_type": score_type,
        "predictions": sanitized_predictions,
        "used_symptoms": list(summary.get("used_symptoms") or []),
        "ignored_symptoms": list(summary.get("ignored_symptoms") or []),
        "limitation_note": SVM_LIMITATION_NOTE,
        "unavailable_reason": unavailable_pred_reason,
    }

    # Module 4: Risk Assessment
    rf = risk_row.risk_factors if isinstance(risk_row.risk_factors, dict) else {}
    risk_section = {
        "risk_assessment_id": risk_row.assessment_id,
        "assessed_at": risk_row.created_at.isoformat() if risk_row.created_at else None,
        "risk_category": risk_row.risk_category,
        "risk_score": risk_row.risk_score,
        "severity_level": risk_row.severity_level,
        "assessment_status": risk_row.assessment_status,
        "emergency_flag": bool(risk_row.emergency_flag),
        "emergency_reasons": list(risk_row.emergency_reasons or []),
        "contributing_factors": list(rf.get("contributing") or []),
        "unavailable_factors": list(rf.get("unavailable") or []),
        "explanation": risk_row.explanation,
        "guidance": list(risk_row.guidance or []),
        "methodology_version": risk_row.methodology_version,
    }

    # Module 5: Treatment Recommendations (only actual stored recommendations; never fabricated)
    if rec_bundle is not None and isinstance(rec_bundle.structured_recommendations, dict):
        sr = rec_bundle.structured_recommendations
        rec_section = {
            "available": True,
            "bundle_id": rec_bundle.id,
            "primary_condition": rec_bundle.primary_condition,
            "condition_group": rec_bundle.condition_group,
            "prediction_uncertain": bool(rec_bundle.prediction_uncertain),
            "uncertainty_note": rec_bundle.uncertainty_note,
            "emergency_priority": bool(rec_bundle.emergency_priority),
            "healthcare_recommendations": list(sr.get("healthcare_recommendations") or []),
            "preventive_care": list(sr.get("preventive_care") or []),
            "lifestyle_advice": list(sr.get("lifestyle_advice") or []),
            "follow_up_guidance": list(sr.get("follow_up_guidance") or []),
            "unavailable_reason": None,
        }
    else:
        rec_section = {
            "available": False,
            "bundle_id": None,
            "primary_condition": None,
            "condition_group": None,
            "prediction_uncertain": None,
            "uncertainty_note": None,
            "emergency_priority": bool(risk_row.emergency_flag),
            "healthcare_recommendations": [],
            "preventive_care": [],
            "lifestyle_advice": [],
            "follow_up_guidance": [],
            "unavailable_reason": (
                "Treatment recommendations (Module 5) had not been generated for this assessment when this report was created."
            ),
        }

    return {
        "patient_info": patient_section,
        "symptom_analysis": symptom_section,
        "disease_prediction": prediction_section,
        "risk_assessment": risk_section,
        "treatment_recommendations": rec_section,
        "disclaimer": OFFICIAL_DISCLAIMER,
    }


def generate_or_get(
    db: Session,
    user: User,
    risk_assessment_id: str | None = None,
    symptom_assessment_id: str | None = None,
) -> tuple[HealthReport, bool]:
    """Create a persisted HealthReport snapshot for the patient, or return the existing one if already generated."""
    risk_row = _resolve_risk_assessment(db, user.id, risk_assessment_id, symptom_assessment_id)

    existing = db.execute(
        select(HealthReport).where(
            HealthReport.user_id == user.id,
            HealthReport.risk_assessment_id == risk_row.assessment_id,
        )
    ).scalar_one_or_none()

    if existing is not None:
        return existing, False

    # Look up Module 2 row (if numeric ID matches an existing record owned by the user)
    symptom_row = None
    if str(risk_row.symptom_assessment_id).isdigit():
        candidate = db.get(SymptomAssessment, int(risk_row.symptom_assessment_id))
        if candidate is not None and candidate.user_id == user.id:
            symptom_row = candidate

    # Look up Module 5 bundle if generated for this risk assessment
    rec_bundle = db.execute(
        select(RecommendationBundle).where(
            RecommendationBundle.user_id == user.id,
            RecommendationBundle.risk_assessment_id == risk_row.assessment_id,
        )
    ).scalar_one_or_none()

    snapshot = _build_snapshot(db, user, risk_row, symptom_row, rec_bundle)

    report = HealthReport(
        user_id=user.id,
        symptom_assessment_id=str(risk_row.symptom_assessment_id),
        risk_assessment_id=risk_row.assessment_id,
        recommendation_bundle_id=rec_bundle.id if rec_bundle else None,
        report_snapshot=snapshot,
    )
    db.add(report)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.execute(
            select(HealthReport).where(
                HealthReport.user_id == user.id,
                HealthReport.risk_assessment_id == risk_row.assessment_id,
            )
        ).scalar_one()
        return existing, False
    except Exception:
        db.rollback()
        raise

    db.refresh(report)
    log.info("health report %s created for user=%s risk_assessment=%s", report.report_id, user.id, risk_row.assessment_id)
    return report, True


def get_owned_report(db: Session, user_id: int, report_id: str) -> HealthReport:
    report = db.get(HealthReport, report_id)
    if report is None or report.user_id != user_id:
        raise NotFound("Health report not found.")
    return report


def list_reports(
    db: Session, user_id: int, limit: int = 20, offset: int = 0
) -> tuple[list[HealthReportListItem], int]:
    q = select(HealthReport).where(HealthReport.user_id == user_id)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = (
        db.execute(q.order_by(HealthReport.created_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )

    items: list[HealthReportListItem] = []
    for r in rows:
        snap = r.report_snapshot or {}
        ra = snap.get("risk_assessment") or {}
        dp = snap.get("disease_prediction") or {}
        tr = snap.get("treatment_recommendations") or {}
        preds = dp.get("predictions") or []
        top_disease = preds[0].get("disease") if preds and isinstance(preds[0], dict) else None

        items.append(
            HealthReportListItem(
                report_id=r.report_id,
                symptom_assessment_id=r.symptom_assessment_id,
                risk_assessment_id=r.risk_assessment_id,
                risk_category=ra.get("risk_category", "UNKNOWN"),
                severity_level=ra.get("severity_level", "UNKNOWN"),
                primary_prediction=top_disease,
                emergency_flag=bool(ra.get("emergency_flag", False)),
                has_recommendations=bool(tr.get("available", False)),
                created_at=r.created_at,
            )
        )
    return items, total


def get_patient_summary(db: Session, user: User) -> PatientHealthSummaryOut:
    """Aggregate overview of the authenticated patient's activity across Modules 1-6."""
    sa_count = db.scalar(
        select(func.count()).select_from(SymptomAssessment).where(SymptomAssessment.user_id == user.id)
    ) or 0
    ra_count = db.scalar(
        select(func.count()).select_from(RiskAssessment).where(RiskAssessment.user_id == user.id)
    ) or 0
    rec_count = db.scalar(
        select(func.count()).select_from(RecommendationBundle).where(RecommendationBundle.user_id == user.id)
    ) or 0
    hr_count = db.scalar(
        select(func.count()).select_from(HealthReport).where(HealthReport.user_id == user.id)
    ) or 0

    latest_ra = db.execute(
        select(RiskAssessment)
        .where(RiskAssessment.user_id == user.id)
        .order_by(RiskAssessment.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    recent_sa = (
        db.execute(
            select(SymptomAssessment)
            .where(SymptomAssessment.user_id == user.id)
            .order_by(SymptomAssessment.created_at.desc())
            .limit(3)
        )
        .scalars()
        .all()
    )
    seen_symptoms: list[str] = []
    for sa in recent_sa:
        for s in sa.selected_symptoms or []:
            if s not in seen_symptoms:
                seen_symptoms.append(s)

    recent_ras = (
        db.execute(
            select(RiskAssessment)
            .where(RiskAssessment.user_id == user.id, RiskAssessment.prediction_status == "available")
            .order_by(RiskAssessment.created_at.desc())
            .limit(3)
        )
        .scalars()
        .all()
    )
    seen_preds: list[str] = []
    for ra in recent_ras:
        summary = ra.prediction_summary or {}
        top = summary.get("top") if isinstance(summary, dict) else []
        if top and isinstance(top[0], dict) and top[0].get("disease"):
            d = str(top[0]["disease"])
            if d not in seen_preds:
                seen_preds.append(d)

    active_records = (
        db.execute(
            select(MedicalRecord)
            .where(MedicalRecord.patient_id == user.id, MedicalRecord.status.in_(["active", "chronic"]))
            .order_by(MedicalRecord.created_at.desc())
        )
        .scalars()
        .all()
    )

    return PatientHealthSummaryOut(
        patient_name=user.full_name,
        total_symptom_assessments=sa_count,
        total_risk_assessments=ra_count,
        total_recommendation_bundles=rec_count,
        total_health_reports=hr_count,
        latest_risk_category=latest_ra.risk_category if latest_ra else None,
        latest_risk_date=latest_ra.created_at.isoformat() if latest_ra and latest_ra.created_at else None,
        recent_symptoms=seen_symptoms[:10],
        recent_predictions=seen_preds[:5],
        active_conditions=[r.title for r in active_records[:6]],
    )


def to_out(report: HealthReport) -> HealthReportOut:
    snap = report.report_snapshot or {}
    return HealthReportOut(
        report_id=report.report_id,
        user_id=report.user_id,
        symptom_assessment_id=report.symptom_assessment_id,
        risk_assessment_id=report.risk_assessment_id,
        recommendation_bundle_id=report.recommendation_bundle_id,
        created_at=report.created_at,
        patient_info=PatientSectionOut(**snap["patient_info"]),
        symptom_analysis=SymptomAnalysisSectionOut(**snap["symptom_analysis"]),
        disease_prediction=DiseasePredictionSectionOut(**snap["disease_prediction"]),
        risk_assessment=RiskAssessmentSectionOut(**snap["risk_assessment"]),
        treatment_recommendations=TreatmentRecommendationsSectionOut(**snap["treatment_recommendations"]),
        disclaimer=snap.get("disclaimer", OFFICIAL_DISCLAIMER),
    )