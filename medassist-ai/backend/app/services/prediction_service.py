import json
import math
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[2] / "ml"

_model = None
_label_encoder = None
_metadata = None


def _load_artifacts():
    global _model, _label_encoder, _metadata
    if _model is None:
        _model = joblib.load(ML_DIR / "model.joblib")
        _label_encoder = joblib.load(ML_DIR / "label_encoder.joblib")
        with open(ML_DIR / "feature_names.json", "r", encoding="utf-8") as f:
            _metadata = json.load(f)
    return _model, _label_encoder, _metadata


def _normalize_gender(gender: str) -> str:
    g = (gender or "").strip().lower()
    if g == "male":
        return "Male"
    if g == "female":
        return "Female"
    return gender.title() if gender else "Female"


def predict_diseases(
    symptoms: Dict[str, Any],
    medical_context: Dict[str, Any],
    top_k: int = 3,
) -> Dict[str, Any]:
    model, le, meta = _load_artifacts()

    age = symptoms.get("age") if symptoms.get("age") is not None else medical_context.get("age", 30)
    raw_gender = symptoms.get("gender") or medical_context.get("gender", "Female")
    gender = _normalize_gender(raw_gender)

    row = {
        "Fever": int(bool(symptoms.get("fever", False))),
        "Cough": int(bool(symptoms.get("cough", False))),
        "Fatigue": int(bool(symptoms.get("fatigue", False))),
        "Difficulty Breathing": int(bool(symptoms.get("difficulty_breathing", False))),
        "Age": int(age),
        "Gender": gender,
        "Blood Pressure": symptoms.get("blood_pressure", "Normal"),
        "Cholesterol Level": symptoms.get("cholesterol_level", "Normal"),
    }

    X_input = pd.DataFrame([row], columns=meta["feature_cols"])
    probs = model.predict_proba(X_input)[0]

    # Sort descending and take Top-K
    top_indices = np.argsort(probs)[::-1][:top_k]
    class_labels = model.classes_

    predictions = []
    for rank, idx in enumerate(top_indices, start=1):
        disease_name = le.inverse_transform([class_labels[idx]])[0]
        predictions.append({
            "rank": rank,
            "disease": str(disease_name),
            "probability": round(float(probs[idx]), 4),
        })

    # Confidence scoring
    top1 = float(probs[top_indices[0]])
    top2 = float(probs[top_indices[1]]) if len(top_indices) > 1 else 0.0
    margin = round(top1 - top2, 4)

    eps = 1e-12
    entropy = -float(np.sum(probs * np.log(probs + eps)))
    max_entropy = math.log(len(probs)) if len(probs) > 1 else 1.0
    norm_entropy = round(entropy / max_entropy, 4)

    if top1 >= 0.50 and margin >= 0.20:
        conf_level = "High"
    elif top1 >= 0.25:
        conf_level = "Moderate"
    else:
        conf_level = "Low"

    return {
        "algorithm": meta.get("algorithm", "RandomForestClassifier"),
        "predictions": predictions,
        "confidence": {
            "top_probability": round(top1, 4),
            "margin_top1_top2": margin,
            "normalized_entropy": norm_entropy,
            "confidence_level": conf_level,
        },
        "patient_context_used": {
            "age": int(age),
            "gender": gender,
            "has_respiratory_history": medical_context.get("has_respiratory_history", False),
            "has_cardiovascular_history": medical_context.get("has_cardiovascular_history", False),
            "has_diabetic_history": medical_context.get("has_diabetic_history", False),
            "chronic_conditions": medical_context.get("chronic_conditions", []),
        },
        "disclaimer": (
            "MedAssist AI provides preliminary decision-support predictions only. "
            "Model confidence does not represent confirmed medical certainty. "
            "Always consult a qualified healthcare professional."
        ),
    }
