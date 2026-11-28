"""Preprocessing for the SVM disease-prediction model (Module 3).

What this file does
-------------------
1. Loads datasets/DiseaseAndSymptoms.csv (columns: Disease, Symptom_1 ... Symptom_17).
2. Cleans the text (extra spaces, blank cells, upper/lower case).
3. Turns each row into a *list of symptoms* and then into a multi-hot (0/1) vector.
4. Provides helpers that are reused when we test the model and, later, when the
   FastAPI backend wants to predict.

Why multi-hot (0/1) features suit an SVM
----------------------------------------
Each row of the CSV has up to 17 symptom slots, and the ORDER of the slots means
nothing (fever in Symptom_1 is the same as fever in Symptom_5). So we build one
column per symptom: 1 = the patient has it, 0 = not. Every feature is then on the
same 0/1 scale, so no extra scaling is needed, and SVMs work well on this kind of
high-dimensional, mostly-zero data.

This is an educational model. It is NOT a medical diagnosis tool.
"""

import re
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer

# ml/svm/preprocessing.py -> parents[2] is the project root (medassist-ai)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV = PROJECT_ROOT / "datasets" / "DiseaseAndSymptoms.csv"
SVM_DIR = Path(__file__).resolve().parent
MODEL_DIR = SVM_DIR / "model"
MODEL_PATH = MODEL_DIR / "svm_model.joblib"
TEST_SPLIT_PATH = MODEL_DIR / "test_split.joblib"

TARGET_COL = "Disease"
SYMPTOM_PREFIX = "Symptom_"
RANDOM_STATE = 42


# ----------------------------------------------------------------------------
# Text cleaning
# ----------------------------------------------------------------------------
def _is_blank(value) -> bool:
    return value is None or (not isinstance(value, str) and pd.isna(value))


def clean_symptom(value):
    """' Skin_Rash ' -> 'skin_rash'.  Blank / empty values -> None.

    Also repairs names like 'dischromic _patches' (a space before an underscore).
    """
    if _is_blank(value):
        return None
    text = str(value).strip().lower()
    if not text or text == "nan":
        return None
    text = re.sub(r"\s*_\s*", "_", text)  # 'a _b' -> 'a_b'
    text = re.sub(r"\s+", "_", text)      # 'a b'  -> 'a_b'
    return text


def clean_disease(value):
    """Trim and collapse extra spaces in a disease name. Blank -> None."""
    if _is_blank(value):
        return None
    text = " ".join(str(value).split())
    return text or None


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------
def load_raw(csv_path=DEFAULT_CSV):
    """Read the CSV exactly as it is. Returns (dataframe, list_of_symptom_columns)."""
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {csv_path}\n"
            "Put DiseaseAndSymptoms.csv in the project's 'datasets' folder, "
            "or pass the path with --data."
        )
    df = pd.read_csv(csv_path)
    df.columns = [str(c).strip() for c in df.columns]
    if TARGET_COL not in df.columns:
        raise ValueError(f"Column '{TARGET_COL}' not found. Columns are: {list(df.columns)}")
    symptom_cols = [c for c in df.columns if c.startswith(SYMPTOM_PREFIX)]
    if not symptom_cols:
        raise ValueError(f"No columns starting with '{SYMPTOM_PREFIX}' found: {list(df.columns)}")

    def number(col):  # sort Symptom_2 before Symptom_10
        digits = re.sub(r"\D", "", col)
        return int(digits) if digits else 0

    return df, sorted(symptom_cols, key=number)


def prepare_data(csv_path=DEFAULT_CSV, drop_duplicates=True):
    """Load + clean the CSV.

    Returns (records, info):
      records : DataFrame with columns 'disease' and 'symptoms' (a sorted list of names)
      info    : dictionary of counts that explain what the cleaning did
    """
    df, symptom_cols = load_raw(csv_path)
    info = {"raw_rows": int(len(df)), "symptom_columns": len(symptom_cols)}

    diseases = df[TARGET_COL].map(clean_disease)
    symptom_lists = [
        sorted({s for s in map(clean_symptom, row) if s})  # set removes repeats inside a row
        for row in df[symptom_cols].itertuples(index=False, name=None)
    ]
    records = pd.DataFrame({"disease": diseases, "symptoms": symptom_lists})

    missing_disease = records["disease"].isna()
    no_symptoms = records["symptoms"].map(len) == 0
    info["dropped_missing_disease"] = int(missing_disease.sum())
    info["dropped_no_symptoms"] = int((no_symptoms & ~missing_disease).sum())
    records = records[~missing_disease & ~no_symptoms].reset_index(drop=True)

    # Two rows are duplicates if they have the same disease AND the same set of symptoms
    # (symptom order does not matter).
    key = records["disease"] + "|" + records["symptoms"].map(",".join)
    duplicate_mask = key.duplicated()
    info["duplicates_found"] = int(duplicate_mask.sum())
    if drop_duplicates:
        records = records[~duplicate_mask].reset_index(drop=True)
    info["duplicates_removed"] = info["duplicates_found"] if drop_duplicates else 0
    info["final_rows"] = int(len(records))
    return records, info


# ----------------------------------------------------------------------------
# Encoding (multi-hot)
# ----------------------------------------------------------------------------
def fit_encoder(symptom_lists):
    """Learn the list of symptom columns. Call this on TRAINING data only."""
    encoder = MultiLabelBinarizer()
    encoder.fit(symptom_lists)
    return encoder


def encode_symptoms(encoder, symptom_lists):
    """Turn lists of symptom names into a 0/1 matrix. Unknown symptoms are ignored."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # sklearn warns about unknown names
        return encoder.transform(symptom_lists)


# ----------------------------------------------------------------------------
# Saved-model helpers (used by evaluate_model.py, test_model.py and later FastAPI)
# ----------------------------------------------------------------------------
def load_bundle(path=MODEL_PATH):
    """Load the saved dictionary: {'encoder', 'model', 'model_name', ...}."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Saved model not found: {path}\nRun train_model.py first.")
    return joblib.load(path)


def clean_user_symptoms(symptoms):
    """Check and clean a list of symptom names typed/sent by a user.

    Raises TypeError for badly formatted input. Blank entries are skipped.
    """
    if isinstance(symptoms, (str, bytes)) or not isinstance(symptoms, (list, tuple, set)):
        raise TypeError("symptoms must be a list of symptom names, e.g. ['fever', 'cough']")
    cleaned = []
    for item in symptoms:
        if item is not None and not isinstance(item, str):
            raise TypeError(f"Each symptom must be text, got {type(item).__name__}: {item!r}")
        name = clean_symptom(item)
        if name and name not in cleaned:  # skip blanks and repeats, keep order
            cleaned.append(name)
    return cleaned


def predict_top_k(bundle, symptoms, k=3):
    """Predict the most likely diseases for a list of symptom names.

    Returns a dictionary with the top-k diseases, the symptoms that were used and
    the symptoms the model does not know (these are ignored).

    The 'score' is the SVM decision value: a HIGHER score means the model leans
    more towards that disease. It is NOT a probability or a percentage.
    """
    cleaned = clean_user_symptoms(symptoms)
    if not cleaned:
        raise ValueError("Please provide at least one symptom.")

    known_names = set(bundle["encoder"].classes_)
    used = [s for s in cleaned if s in known_names]
    ignored = [s for s in cleaned if s not in known_names]
    if not used:
        raise ValueError("None of the given symptoms are known to the model: " + ", ".join(ignored))

    X = encode_symptoms(bundle["encoder"], [used])
    model = bundle["model"]
    scores = model.decision_function(X)[0]
    best = np.argsort(scores)[::-1][:k]
    return {
        "predictions": [{"disease": str(model.classes_[i]), "score": float(scores[i])} for i in best],
        "used_symptoms": used,
        "ignored_symptoms": ignored,
    }
