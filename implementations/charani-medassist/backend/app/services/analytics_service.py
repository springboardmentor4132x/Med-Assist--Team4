import json
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.models.user import User, UserRole
from app.models.medical import MedicalRecord
from app.models.symptom import SymptomAssessment
from app.models.prediction import DiseasePrediction
from app.models.risk import RiskAssessment


def get_summary(db: Session) -> dict:
    total_users = db.query(func.count(User.id)).scalar()
    total_patients = db.query(func.count(User.id)).filter(User.role == UserRole.patient).scalar()
    total_doctors = db.query(func.count(User.id)).filter(User.role == UserRole.doctor).scalar()
    total_records = db.query(func.count(MedicalRecord.id)).scalar()
    total_assessments = db.query(func.count(SymptomAssessment.id)).scalar()
    total_predictions = db.query(func.count(DiseasePrediction.id)).scalar()
    total_risk = db.query(func.count(RiskAssessment.id)).scalar()
    emergencies = db.query(func.count(RiskAssessment.id)).filter(RiskAssessment.is_emergency == True).scalar()

    return {
        "total_users": total_users,
        "total_patients": total_patients,
        "total_doctors": total_doctors,
        "total_medical_records": total_records,
        "total_assessments": total_assessments,
        "total_predictions": total_predictions,
        "total_risk_assessments": total_risk,
        "total_emergencies": emergencies,
    }


def get_disease_distribution(db: Session) -> list:
    rows = (
        db.query(DiseasePrediction.predicted_disease, func.count(DiseasePrediction.id).label("count"))
        .group_by(DiseasePrediction.predicted_disease)
        .order_by(desc("count"))
        .limit(10)
        .all()
    )
    return [{"disease": r[0], "count": r[1]} for r in rows]


def get_symptom_trends(db: Session) -> list:
    assessments = db.query(SymptomAssessment.symptoms_reported).all()
    freq = {}
    for (sym_json,) in assessments:
        try:
            syms = json.loads(sym_json)
            for s in syms:
                freq[s] = freq.get(s, 0) + 1
        except Exception:
            pass
    sorted_syms = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
    return [{"symptom": s, "count": c} for s, c in sorted_syms]


def get_risk_distribution(db: Session) -> list:
    rows = (
        db.query(RiskAssessment.severity, func.count(RiskAssessment.id).label("count"))
        .group_by(RiskAssessment.severity)
        .all()
    )
    return [{"severity": r[0], "count": r[1]} for r in rows]


def get_assessment_stats(db: Session) -> dict:
    total = db.query(func.count(SymptomAssessment.id)).scalar()
    avg_risk = db.query(func.avg(RiskAssessment.risk_score)).scalar()
    return {
        "total_assessments": total,
        "average_risk_score": round(float(avg_risk), 2) if avg_risk else 0.0,
    }
