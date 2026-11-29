import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    top_k_accuracy_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder

# Silence expected warning for high class-count vs small dataset size
warnings.filterwarnings("ignore", message="The number of unique classes is greater than 50%")

ML_DIR = Path(__file__).resolve().parent
DATASET_PATH = ML_DIR.parent.parent / "datasets" / "disease_symptoms_patient_profile.csv"

SYMPTOM_COLS = ["Fever", "Cough", "Fatigue", "Difficulty Breathing"]
CATEGORICAL_COLS = ["Gender", "Blood Pressure", "Cholesterol Level"]
NUMERIC_COLS = ["Age"]
FEATURE_COLS = SYMPTOM_COLS + NUMERIC_COLS + CATEGORICAL_COLS


def load_and_prepare_data(csv_path: Path):
    df = pd.read_csv(csv_path)

    # Keep only confirmed Positive disease records
    df_pos = df[df["Outcome Variable"] == "Positive"].copy()
    df_pos["Disease"] = df_pos["Disease"].astype(str).str.strip()

    # Convert Yes/No symptoms to 1/0
    for col in SYMPTOM_COLS:
        df_pos[col] = df_pos[col].map({"Yes": 1, "No": 0}).fillna(0).astype(int)

    le = LabelEncoder()
    df_pos["target"] = le.fit_transform(df_pos["Disease"])

    # Stratified split for diseases with >=2 samples; 1-sample diseases go to train
    counts = df_pos["target"].value_counts()
    multi_mask = df_pos["target"].isin(counts[counts >= 2].index)

    df_multi = df_pos[multi_mask]
    df_single = df_pos[~multi_mask]

    X_train_m, X_test, y_train_m, y_test = train_test_split(
        df_multi[FEATURE_COLS],
        df_multi["target"].values,
        test_size=0.35,
        stratify=df_multi["target"].values,
        random_state=42,
    )

    X_train = pd.concat([X_train_m, df_single[FEATURE_COLS]], ignore_index=True)
    y_train = np.concatenate([y_train_m, df_single["target"].values])

    return df_pos, X_train, X_test, y_train, y_test, le


def build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
            ("num_sym", "passthrough", SYMPTOM_COLS + NUMERIC_COLS),
        ]
    )

    return Pipeline([
        ("prep", preprocessor),
        ("clf", RandomForestClassifier(
            n_estimators=300,
            max_depth=6,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            random_state=42,
        )),
    ])


def main():
    print(f"Loading dataset from: {DATASET_PATH}")
    df_pos, X_train, X_test, y_train, y_test, le = load_and_prepare_data(DATASET_PATH)

    print(f"Total Positive rows: {len(df_pos)} | Unique diseases: {len(le.classes_)}")
    print(f"Train shape: {X_train.shape} | Test shape: {X_test.shape}")

    # 1. Train & Evaluate on split
    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "top_3_accuracy": round(float(top_k_accuracy_score(y_test, y_proba, k=3, labels=pipeline.classes_)), 4),
        "macro_precision": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "macro_recall": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "macro_f1": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
    }

    print("\n=== Random Forest Evaluation (Test Split) ===")
    for k, v in metrics.items():
        print(f"{k:18s}: {v}")
    print(f"Confusion Matrix  : {confusion_matrix(y_test, y_pred).shape}")

    # 2. Refit on 100% of Positive data for production inference
    final_pipeline = build_pipeline()
    final_pipeline.fit(df_pos[FEATURE_COLS], df_pos["target"].values)

    # 3. Save artifacts
    joblib.dump(final_pipeline, ML_DIR / "model.joblib")
    joblib.dump(le, ML_DIR / "label_encoder.joblib")

    metadata = {
        "algorithm": "RandomForestClassifier",
        "symptom_cols": SYMPTOM_COLS,
        "numeric_cols": NUMERIC_COLS,
        "categorical_cols": CATEGORICAL_COLS,
        "feature_cols": FEATURE_COLS,
        "allowed_values": {
            "Gender": sorted(df_pos["Gender"].unique().tolist()),
            "Blood Pressure": sorted(df_pos["Blood Pressure"].unique().tolist()),
            "Cholesterol Level": sorted(df_pos["Cholesterol Level"].unique().tolist()),
        },
        "num_classes": len(le.classes_),
        "evaluation_metrics": metrics,
    }
    with open(ML_DIR / "feature_names.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("\nSaved artifacts to:", ML_DIR)
    print(" - model.joblib")
    print(" - label_encoder.joblib")
    print(" - feature_names.json")


if __name__ == "__main__":
    main()