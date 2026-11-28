"""Task C - train the SVM and save it.

Run:  .\\.venv\\Scripts\\python.exe train_model.py
Options:
  --data PATH          CSV file (default: ../../datasets/DiseaseAndSymptoms.csv)
  --keep-duplicates    do NOT remove duplicate rows (see README: results get inflated)
  --test-size 0.2      share of rows kept aside for the final test

Steps
-----
1. Load and clean the data (preprocessing.py).
2. Split into TRAIN and TEST (random_state=42, stratified = every disease appears
   in both parts in the same proportion). The test part is not touched again until
   evaluate_model.py.
3. Learn the symptom columns from the TRAIN part only (no leakage).
4. Try a few SVM settings using cross-validation INSIDE the training part, and pick
   the best one. The test set is never used to choose anything.
5. Re-train the chosen SVM on the full training part and save everything.
"""

import argparse
import json
import platform
import warnings

import joblib
import numpy as np
import sklearn
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.svm import SVC, LinearSVC

from preprocessing import (DEFAULT_CSV, MODEL_DIR, MODEL_PATH, RANDOM_STATE,
                           TEST_SPLIT_PATH, encode_symptoms, fit_encoder, prepare_data)


def candidate_models():
    """SVM settings to compare. C controls how strictly the SVM fits the training data:
    small C = smoother/simpler, large C = fits training data harder."""
    models = {}
    for c in (0.1, 1, 10):
        models[f"LinearSVC (C={c})"] = lambda c=c: LinearSVC(
            C=c, max_iter=20000, random_state=RANDOM_STATE, dual="auto")
    for c in (1, 10):
        models[f"SVC rbf (C={c})"] = lambda c=c: SVC(
            kernel="rbf", C=c, gamma="scale", random_state=RANDOM_STATE)
    return models


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(DEFAULT_CSV))
    parser.add_argument("--keep-duplicates", action="store_true")
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()
    drop_duplicates = not args.keep_duplicates

    # 1. Load + clean
    records, info = prepare_data(args.data, drop_duplicates=drop_duplicates)
    print("=== DATA ===")
    print(f"Raw rows: {info['raw_rows']}")
    print(f"Dropped (no disease / no symptoms): {info['dropped_missing_disease']} / {info['dropped_no_symptoms']}")
    print(f"Duplicate rows found: {info['duplicates_found']}  -> removed: {info['duplicates_removed']}")
    print(f"Rows used: {info['final_rows']}")
    class_counts = records["disease"].value_counts()
    print(f"Diseases: {class_counts.size}  (rows per disease: min={class_counts.min()}, max={class_counts.max()})")

    # 2. Split (stratified when every disease has at least 2 rows)
    stratify = records["disease"] if class_counts.min() >= 2 else None
    if stratify is None:
        print("WARNING: some diseases have only 1 row, so the split cannot be stratified.")
    try:
        train_rec, test_rec = train_test_split(
            records, test_size=args.test_size, random_state=RANDOM_STATE, stratify=stratify)
    except ValueError as err:
        print(f"WARNING: stratified split failed ({err}); using a plain random split.")
        train_rec, test_rec = train_test_split(records, test_size=args.test_size, random_state=RANDOM_STATE)
    print(f"\n=== SPLIT (random_state={RANDOM_STATE}) ===")
    print(f"Train rows: {len(train_rec)}   Test rows: {len(test_rec)}")

    # 3. Encode: learn symptom columns from TRAIN only
    encoder = fit_encoder(train_rec["symptoms"])
    X_train = encode_symptoms(encoder, train_rec["symptoms"])
    X_test = encode_symptoms(encoder, test_rec["symptoms"])
    y_train = train_rec["disease"].to_numpy()
    y_test = test_rec["disease"].to_numpy()
    print(f"Symptom features learned from the training rows: {len(encoder.classes_)}")
    print(f"X_train shape: {X_train.shape}   X_test shape: {X_test.shape}")
    unseen = {s for row in test_rec["symptoms"] for s in row} - set(encoder.classes_)
    if unseen:
        print(f"Note: {len(unseen)} symptom(s) appear only in the test rows and are ignored: {sorted(unseen)}")

    # 4. Choose the SVM setting with cross-validation on the TRAINING part only
    _, train_class_counts = np.unique(y_train, return_counts=True)
    n_splits = int(min(5, train_class_counts.min()))
    candidates = candidate_models()
    cv_results = {}
    if n_splits >= 2:
        print(f"\n=== MODEL SELECTION: {n_splits}-fold cross-validation on the training rows ===")
        cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)
        for name, make in candidates.items():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                scores = cross_validate(make(), X_train, y_train, cv=cv,
                                        scoring=("accuracy", "f1_macro"))
            cv_results[name] = {"cv_accuracy": float(scores["test_accuracy"].mean()),
                                "cv_f1_macro": float(scores["test_f1_macro"].mean())}
            print(f"{name:22s} accuracy={cv_results[name]['cv_accuracy']:.4f}  "
                  f"f1_macro={cv_results[name]['cv_f1_macro']:.4f}")
        best_name = max(cv_results, key=lambda n: cv_results[n]["cv_f1_macro"])
    else:
        print("WARNING: too few rows per disease for cross-validation; using LinearSVC (C=1).")
        best_name = "LinearSVC (C=1)"
    print(f"\nChosen model: {best_name}")

    # 5. Fit the chosen model on the whole training part and save
    model = candidates[best_name]()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model.fit(X_train, y_train)
    for w in caught:
        print(f"Training warning: {w.message}")
    print(f"Training accuracy (on the training rows only): {model.score(X_train, y_train):.4f}")

    MODEL_DIR.mkdir(exist_ok=True)
    bundle = {
        "encoder": encoder,
        "model": model,
        "model_name": best_name,
        "model_params": model.get_params(),
        "symptoms": list(encoder.classes_),
        "diseases": [str(c) for c in model.classes_],
        "random_state": RANDOM_STATE,
        "drop_duplicates": drop_duplicates,
        "sklearn_version": sklearn.__version__,
        "python_version": platform.python_version(),
    }
    joblib.dump(bundle, MODEL_PATH)
    joblib.dump({
        "X_test": X_test, "y_test": y_test,
        "test_symptoms": list(test_rec["symptoms"]),
        "y_pred": model.predict(X_test),   # predictions kept so evaluate/test can cross-check
    }, TEST_SPLIT_PATH)

    summary = {
        "data_file": str(args.data), "data_info": info, "drop_duplicates": drop_duplicates,
        "n_diseases": int(class_counts.size), "n_symptom_features": int(len(encoder.classes_)),
        "train_rows": int(len(train_rec)), "test_rows": int(len(test_rec)),
        "cv_folds": n_splits, "cv_results": cv_results, "chosen_model": best_name,
        "model_params": {k: str(v) for k, v in model.get_params().items()},
        "random_state": RANDOM_STATE, "sklearn_version": sklearn.__version__,
    }
    (MODEL_DIR / "training_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== SAVED ===")
    print(f"Model + encoder : {MODEL_PATH}")
    print(f"Test split      : {TEST_SPLIT_PATH}")
    print(f"Training summary: {MODEL_DIR / 'training_summary.json'}")
    print("\nNext: run evaluate_model.py")


if __name__ == "__main__":
    main()
