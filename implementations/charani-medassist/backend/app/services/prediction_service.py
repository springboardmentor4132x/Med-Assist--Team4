import json
import os
from pathlib import Path
import joblib
import numpy as np
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models.prediction import DiseasePrediction
from app.models.symptom import SymptomAssessment

MODEL_PATH = Path(__file__).parent.parent.parent.parent / "ml" / "models" / "disease_svm.pkl"
ENCODER_PATH = Path(__file__).parent.parent.parent.parent / "ml" / "models" / "label_encoder.pkl"
FEATURE_PATH = Path(__file__).parent.parent.parent.parent / "ml" / "models" / "feature_columns.pkl"

_model = None
_encoder = None
_features = None


def _load_model():
    global _model, _encoder, _features
    if _model is None:
        if not MODEL_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail="ML model not available. Please train the model first by running ml/train.py"
            )
        _model = joblib.load(MODEL_PATH)
        _encoder = joblib.load(ENCODER_PATH)
        _features = joblib.load(FEATURE_PATH)
    return _model, _encoder, _features


def predict_disease(symptoms: list[str]) -> dict:
    model, encoder, feature_cols = _load_model()
    input_vector = np.zeros(len(feature_cols))
    for sym in symptoms:
        sym_clean = sym.strip().lower().replace(" ", "_")
        if sym_clean in feature_cols:
            input_vector[feature_cols.index(sym_clean)] = 1

    prediction = model.predict([input_vector])[0]
    disease_name = encoder.inverse_transform([prediction])[0]

    confidence = None
    all_probs = None
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba([input_vector])[0]
        confidence = float(probs.max())
        prob_dict = {encoder.inverse_transform([i])[0]: float(p) for i, p in enumerate(probs)}
        all_probs = json.dumps(prob_dict)

    return {
        "predicted_disease": disease_name,
        "confidence_score": confidence,
        "all_probabilities": all_probs,
    }


def save_prediction(db: Session, assessment_id: int, result: dict) -> DiseasePrediction:
    pred = DiseasePrediction(
        assessment_id=assessment_id,
        predicted_disease=result["predicted_disease"],
        confidence_score=result.get("confidence_score"),
        all_probabilities=result.get("all_probabilities"),
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred
