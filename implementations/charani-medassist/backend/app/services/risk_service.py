import json
from sqlalchemy.orm import Session
from app.models.risk import RiskAssessment, TreatmentRecommendation
from app.schemas.risk import RiskAssessmentCreate

EMERGENCY_SYMPTOMS = {"chest_pain", "shortness_of_breath", "palpitations", "blurred_vision"}

SEVERITY_THRESHOLDS = {
    "critical": 75,
    "high": 50,
    "moderate": 25,
    "low": 0,
}

COMORBIDITY_WEIGHTS = {
    "has_diabetes": 10,
    "has_hypertension": 10,
    "has_heart_disease": 20,
    "is_smoker": 8,
}

SYMPTOM_WEIGHTS = {
    "chest_pain": 20,
    "shortness_of_breath": 18,
    "palpitations": 15,
    "blurred_vision": 10,
    "fever": 8,
    "dizziness": 8,
    "swelling": 7,
    "weight_loss": 7,
    "fatigue": 5,
    "headache": 5,
}


def _classify_severity(score: float) -> str:
    if score >= SEVERITY_THRESHOLDS["critical"]:
        return "critical"
    if score >= SEVERITY_THRESHOLDS["high"]:
        return "high"
    if score >= SEVERITY_THRESHOLDS["moderate"]:
        return "moderate"
    return "low"


def _calculate_score(data: RiskAssessmentCreate) -> tuple[float, list, list, bool, str]:
    score = 0.0
    factors = []
    explanations = []

    # Symptom scoring
    for sym in data.symptoms:
        sym_clean = sym.strip().lower().replace(" ", "_")
        weight = SYMPTOM_WEIGHTS.get(sym_clean, 3)
        score += weight
        factors.append(sym_clean)
        explanations.append(f"Symptom '{sym_clean}' contributes {weight} points to the risk score.")

    # Comorbidity scoring
    for comorb, weight in COMORBIDITY_WEIGHTS.items():
        if getattr(data, comorb, False):
            score += weight
            factors.append(comorb)
            explanations.append(f"Pre-existing condition '{comorb}' adds {weight} points.")

    # Age factor
    if data.age:
        if data.age > 65:
            score += 10
            factors.append("age_over_65")
            explanations.append("Age over 65 is a risk factor, adding 10 points.")
        elif data.age > 50:
            score += 5
            factors.append("age_50_to_65")
            explanations.append("Age between 50 and 65 adds 5 points.")

    # BMI factor
    if data.bmi:
        if data.bmi >= 30:
            score += 7
            factors.append("obesity")
            explanations.append("BMI ≥ 30 (obesity) adds 7 points.")
        elif data.bmi >= 25:
            score += 3
            factors.append("overweight")
            explanations.append("BMI 25–30 (overweight) adds 3 points.")

    score = min(score, 100.0)

    # Emergency detection
    sym_set = {s.strip().lower().replace(" ", "_") for s in data.symptoms}
    is_emergency = bool(EMERGENCY_SYMPTOMS & sym_set)
    emergency_msg = None
    if is_emergency:
        triggered = EMERGENCY_SYMPTOMS & sym_set
        emergency_msg = (
            f"EMERGENCY WARNING: Symptoms {list(triggered)} may indicate a serious condition. "
            "Seek immediate medical attention."
        )

    return score, factors, explanations, is_emergency, emergency_msg


def create_risk_assessment(db: Session, patient_id: int, data: RiskAssessmentCreate) -> RiskAssessment:
    score, factors, explanations, is_emergency, emergency_msg = _calculate_score(data)
    severity = _classify_severity(score)

    ra = RiskAssessment(
        patient_id=patient_id,
        assessment_id=data.assessment_id,
        risk_score=score,
        severity=severity,
        risk_factors=json.dumps(factors),
        explanations=json.dumps(explanations),
        is_emergency=is_emergency,
        emergency_message=emergency_msg,
    )
    db.add(ra)
    db.commit()
    db.refresh(ra)

    # Auto-generate recommendations
    _generate_recommendations(db, ra, data.symptoms, severity)
    return ra


def _generate_recommendations(db: Session, ra: RiskAssessment, symptoms: list, severity: str):
    recs = []
    lifestyle = []
    warnings = []

    if severity in ("high", "critical"):
        recs.append("Consult a healthcare professional immediately.")
        warnings.append("Your risk score is elevated. Do not delay seeking medical care.")

    if "chest_pain" in symptoms or "shortness_of_breath" in symptoms:
        recs.append("Seek emergency medical care if symptoms are severe or sudden.")
        warnings.append("Chest pain and shortness of breath may indicate a cardiac event.")

    if "fever" in symptoms:
        recs.append("Monitor temperature regularly and stay well hydrated.")
        lifestyle.append("Rest and drink plenty of fluids.")

    if "fatigue" in symptoms:
        lifestyle.append("Ensure 7–9 hours of sleep per night.")
        lifestyle.append("Avoid strenuous physical activity until evaluated.")

    lifestyle.extend([
        "Maintain a balanced, nutritious diet.",
        "Engage in moderate physical activity as tolerated.",
        "Avoid tobacco and excessive alcohol.",
        "Monitor blood pressure and blood sugar if applicable.",
    ])

    recs.append("Keep a record of symptoms and share them with your healthcare provider.")

    guidance = (
        "These recommendations are general health guidance generated based on the reported "
        "symptoms and risk factors. They are not a substitute for professional medical advice."
    )
    disclaimer = (
        "This is a decision-support output only. Always consult a qualified medical professional "
        "before making health decisions."
    )

    rec = TreatmentRecommendation(
        risk_assessment_id=ra.id,
        patient_id=ra.patient_id,
        recommendations=json.dumps(recs),
        lifestyle_tips=json.dumps(lifestyle),
        warnings=json.dumps(warnings),
        general_guidance=guidance,
        disclaimer=disclaimer,
    )
    db.add(rec)
    db.commit()


def get_risk_assessments(db: Session, patient_id: int, skip: int = 0, limit: int = 20):
    return (
        db.query(RiskAssessment)
        .filter(RiskAssessment.patient_id == patient_id)
        .order_by(RiskAssessment.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_risk_assessment(db: Session, ra_id: int, patient_id: int) -> RiskAssessment:
    ra = db.query(RiskAssessment).filter(
        RiskAssessment.id == ra_id,
        RiskAssessment.patient_id == patient_id,
    ).first()
    if not ra:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Risk assessment not found")
    return ra


def get_recommendations(db: Session, patient_id: int, skip: int = 0, limit: int = 20):
    return (
        db.query(TreatmentRecommendation)
        .filter(TreatmentRecommendation.patient_id == patient_id)
        .order_by(TreatmentRecommendation.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_recommendation_for_assessment(db: Session, ra_id: int, patient_id: int):
    rec = db.query(TreatmentRecommendation).filter(
        TreatmentRecommendation.risk_assessment_id == ra_id,
        TreatmentRecommendation.patient_id == patient_id,
    ).first()
    if not rec:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return rec
