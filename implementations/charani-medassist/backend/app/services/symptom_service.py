import json
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException
from app.models.symptom import Symptom, SymptomAssessment
from app.schemas.symptom import AssessmentCreate

# Seed data for symptoms catalogue
SYMPTOM_SEED = [
    {"name": "fever", "description": "Elevated body temperature above 38°C", "category": "general", "severity_weight": 3},
    {"name": "cough", "description": "Sudden expulsion of air from the lungs", "category": "respiratory", "severity_weight": 2},
    {"name": "fatigue", "description": "Persistent tiredness or exhaustion", "category": "general", "severity_weight": 2},
    {"name": "headache", "description": "Pain in the head or neck region", "category": "neurological", "severity_weight": 2},
    {"name": "chest_pain", "description": "Discomfort or pain in the chest area", "category": "cardiovascular", "severity_weight": 5},
    {"name": "shortness_of_breath", "description": "Difficulty breathing or dyspnea", "category": "respiratory", "severity_weight": 5},
    {"name": "nausea", "description": "Feeling of sickness with an inclination to vomit", "category": "gastrointestinal", "severity_weight": 2},
    {"name": "vomiting", "description": "Forceful expulsion of stomach contents", "category": "gastrointestinal", "severity_weight": 3},
    {"name": "diarrhea", "description": "Loose, watery bowel movements", "category": "gastrointestinal", "severity_weight": 3},
    {"name": "abdominal_pain", "description": "Pain or discomfort in the abdomen", "category": "gastrointestinal", "severity_weight": 3},
    {"name": "joint_pain", "description": "Pain in one or more joints", "category": "musculoskeletal", "severity_weight": 2},
    {"name": "muscle_pain", "description": "Aching or soreness in muscles", "category": "musculoskeletal", "severity_weight": 2},
    {"name": "rash", "description": "Visible change in skin color or texture", "category": "dermatological", "severity_weight": 2},
    {"name": "sore_throat", "description": "Pain or irritation in the throat", "category": "respiratory", "severity_weight": 2},
    {"name": "runny_nose", "description": "Excess nasal discharge", "category": "respiratory", "severity_weight": 1},
    {"name": "loss_of_appetite", "description": "Reduced desire to eat", "category": "general", "severity_weight": 2},
    {"name": "dizziness", "description": "Feeling lightheaded or unsteady", "category": "neurological", "severity_weight": 3},
    {"name": "sweating", "description": "Excessive perspiration", "category": "general", "severity_weight": 2},
    {"name": "chills", "description": "Feeling of coldness with shivering", "category": "general", "severity_weight": 2},
    {"name": "back_pain", "description": "Pain in the lower or upper back", "category": "musculoskeletal", "severity_weight": 2},
    {"name": "weight_loss", "description": "Unintentional reduction in body weight", "category": "general", "severity_weight": 3},
    {"name": "blurred_vision", "description": "Lack of sharpness in vision", "category": "neurological", "severity_weight": 3},
    {"name": "frequent_urination", "description": "Needing to urinate more than usual", "category": "urological", "severity_weight": 2},
    {"name": "swelling", "description": "Abnormal enlargement of a body part", "category": "general", "severity_weight": 3},
    {"name": "palpitations", "description": "Awareness of rapid or irregular heartbeat", "category": "cardiovascular", "severity_weight": 4},
    {"name": "wheezing", "description": "High-pitched whistling sound when breathing", "category": "respiratory", "severity_weight": 3},
    {"name": "mucus_production", "description": "Excessive phlegm or mucus when coughing", "category": "respiratory", "severity_weight": 2},
    {"name": "mild_fever", "description": "Low-grade fever between 37.5°C and 38.5°C", "category": "general", "severity_weight": 2},
]

# Known symptom correlations
CORRELATIONS = {
    "fever": ["chills", "sweating", "fatigue", "headache"],
    "cough": ["sore_throat", "runny_nose", "shortness_of_breath"],
    "chest_pain": ["shortness_of_breath", "palpitations", "sweating"],
    "nausea": ["vomiting", "abdominal_pain", "loss_of_appetite"],
    "dizziness": ["headache", "blurred_vision", "palpitations"],
    "joint_pain": ["muscle_pain", "swelling", "fatigue"],
}


def seed_symptoms(db: Session):
    for s in SYMPTOM_SEED:
        if not db.query(Symptom).filter(Symptom.name == s["name"]).first():
            db.add(Symptom(**s))
    db.commit()


def get_symptoms(db: Session, search: str = ""):
    q = db.query(Symptom)
    if search:
        q = q.filter(Symptom.name.ilike(f"%{search}%"))
    return q.all()


def create_assessment(db: Session, patient_id: int, data: AssessmentCreate) -> SymptomAssessment:
    symptoms_json = json.dumps(data.symptom_names)
    assessment = SymptomAssessment(
        patient_id=patient_id,
        symptoms_reported=symptoms_json,
        assessment_notes=data.assessment_notes,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


def get_assessments(db: Session, patient_id: int, skip: int = 0, limit: int = 20):
    return (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.patient_id == patient_id)
        .order_by(SymptomAssessment.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_correlations(symptom_name: str) -> dict:
    related = CORRELATIONS.get(symptom_name, [])
    return {"symptom": symptom_name, "related_symptoms": related}
