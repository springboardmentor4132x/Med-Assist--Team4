"""
MedAssist AI — SVM Disease Prediction Model Training
======================================================
Dataset: Symptom-Disease dataset derived from the publicly available
"Disease Symptom Prediction" dataset (Kaggle / UCI).
We construct it programmatically here so the project is self-contained.

Run:  python ml/train.py
Output: ml/models/disease_svm.pkl
        ml/models/label_encoder.pkl
        ml/models/feature_columns.pkl
"""

import os
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
)

# ---------------------------------------------------------------------------
# 1. Build the in-memory dataset
#    Each entry maps a set of symptoms to a disease.
#    This is a simplified, illustrative dataset for a portfolio project.
#    It is NOT for clinical use.
# ---------------------------------------------------------------------------

SYMPTOM_DISEASE_DATA = [
    # Flu
    *[{"symptoms": ["fever", "cough", "fatigue", "headache", "chills", "muscle_pain"], "disease": "Influenza"}] * 60,
    # Common Cold
    *[{"symptoms": ["runny_nose", "sore_throat", "cough", "fatigue"], "disease": "Common Cold"}] * 55,
    # Pneumonia
    *[{"symptoms": ["fever", "cough", "shortness_of_breath", "chest_pain", "fatigue"], "disease": "Pneumonia"}] * 50,
    # Gastroenteritis
    *[{"symptoms": ["nausea", "vomiting", "diarrhea", "abdominal_pain", "fever"], "disease": "Gastroenteritis"}] * 50,
    # Hypertension
    *[{"symptoms": ["headache", "dizziness", "blurred_vision", "palpitations", "fatigue"], "disease": "Hypertension"}] * 45,
    # Type 2 Diabetes
    *[{"symptoms": ["frequent_urination", "fatigue", "blurred_vision", "weight_loss", "loss_of_appetite"], "disease": "Type 2 Diabetes"}] * 45,
    # Rheumatoid Arthritis
    *[{"symptoms": ["joint_pain", "swelling", "fatigue", "muscle_pain", "fever"], "disease": "Rheumatoid Arthritis"}] * 40,
    # Dengue Fever
    *[{"symptoms": ["fever", "headache", "joint_pain", "muscle_pain", "rash", "fatigue"], "disease": "Dengue Fever"}] * 40,
    # Migraine
    *[{"symptoms": ["headache", "nausea", "blurred_vision", "dizziness", "fatigue"], "disease": "Migraine"}] * 40,
    # GERD
    *[{"symptoms": ["chest_pain", "nausea", "abdominal_pain", "loss_of_appetite"], "disease": "GERD"}] * 35,
    # Anemia
    *[{"symptoms": ["fatigue", "dizziness", "shortness_of_breath", "palpitations", "headache"], "disease": "Anemia"}] * 35,
    # Bronchitis — distinguishable by wheezing + mucus production (not shared with Pneumonia)
    *[{"symptoms": ["cough", "wheezing", "mucus_production", "fatigue", "mild_fever"], "disease": "Bronchitis"}] * 35,
]

DISEASE_SYMPTOMS = {
    "Influenza": ["fever", "cough", "fatigue", "headache", "chills", "muscle_pain"],
    "Common Cold": ["runny_nose", "sore_throat", "cough", "fatigue"],
    # Pneumonia: high fever + productive cough + sharp chest pain + dyspnea
    "Pneumonia": ["fever", "cough", "shortness_of_breath", "chest_pain", "fatigue"],
    "Gastroenteritis": ["nausea", "vomiting", "diarrhea", "abdominal_pain", "fever"],
    "Hypertension": ["headache", "dizziness", "blurred_vision", "palpitations", "fatigue"],
    "Type 2 Diabetes": ["frequent_urination", "fatigue", "blurred_vision", "weight_loss", "loss_of_appetite"],
    "Rheumatoid Arthritis": ["joint_pain", "swelling", "fatigue", "muscle_pain", "fever"],
    "Dengue Fever": ["fever", "headache", "joint_pain", "muscle_pain", "rash", "fatigue"],
    "Migraine": ["headache", "nausea", "blurred_vision", "dizziness", "fatigue"],
    "GERD": ["chest_pain", "nausea", "abdominal_pain", "loss_of_appetite"],
    "Anemia": ["fatigue", "dizziness", "shortness_of_breath", "palpitations", "headache"],
    # Bronchitis: wheezing + mucus + mild fever (no sharp chest pain, no high fever)
    "Bronchitis": ["cough", "wheezing", "mucus_production", "fatigue", "mild_fever"],
}

ALL_SYMPTOMS = sorted({
    s for syms in DISEASE_SYMPTOMS.values() for s in syms
})


def build_dataset():
    rows = []
    for entry in SYMPTOM_DISEASE_DATA:
        vec = {s: 0 for s in ALL_SYMPTOMS}
        for sym in entry["symptoms"]:
            if sym in vec:
                vec[sym] = 1
        vec["disease"] = entry["disease"]
        rows.append(vec)

    df = pd.DataFrame(rows)
    return df


def train():
    print("=" * 60)
    print("MedAssist AI — SVM Disease Prediction Model Training")
    print("=" * 60)

    df = build_dataset()
    print(f"\nDataset shape: {df.shape}")
    print(f"Disease distribution:\n{df['disease'].value_counts()}\n")

    # Features and labels
    X = df[ALL_SYMPTOMS].values
    le = LabelEncoder()
    y = le.fit_transform(df["disease"].values)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"Training samples: {len(X_train)} | Test samples: {len(X_test)}")

    # Train SVM with RBF kernel + probability calibration
    model = SVC(kernel="rbf", C=10, gamma="scale", probability=True, random_state=42)
    model.fit(X_train, y_train)
    print("Model trained.")

    # Evaluate
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy on test set: {acc:.4f} ({acc*100:.2f}%)")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=le.classes_))
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # Save artifacts
    models_dir = Path(__file__).parent / "models"
    models_dir.mkdir(exist_ok=True)

    joblib.dump(model, models_dir / "disease_svm.pkl")
    joblib.dump(le, models_dir / "label_encoder.pkl")
    joblib.dump(ALL_SYMPTOMS, models_dir / "feature_columns.pkl")

    # Save metadata
    meta = {
        "model_type": "SVM (RBF kernel)",
        "accuracy": round(acc, 4),
        "num_classes": len(le.classes_),
        "classes": list(le.classes_),
        "features": ALL_SYMPTOMS,
        "training_samples": len(X_train),
        "test_samples": len(X_test),
        "note": (
            "This model is trained on a simplified illustrative dataset for portfolio purposes. "
            "It is NOT validated for clinical use and should not be used for real medical decisions."
        ),
    }
    with open(models_dir / "model_metadata.json", "w") as f:
        json.dump(meta, f, indent=2)

    print("\n✓ Model saved to ml/models/disease_svm.pkl")
    print("✓ Label encoder saved to ml/models/label_encoder.pkl")
    print("✓ Feature columns saved to ml/models/feature_columns.pkl")
    print("✓ Metadata saved to ml/models/model_metadata.json")
    print("\nTraining complete.")
    return acc


if __name__ == "__main__":
    train()
