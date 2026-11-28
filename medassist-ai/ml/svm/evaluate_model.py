"""Task D - measure how good the saved SVM is on the UNSEEN test rows.

Run:  .\\.venv\\Scripts\\python.exe evaluate_model.py

Everything printed here is computed from the real saved model and test data.
Outputs (in model/): metrics.json, classification_report.txt, confusion_matrix.csv,
confusion_matrix.png, evaluation_report.txt

Which averaging is used? (41 diseases = "multiclass")
  macro    : compute the score for each disease, then average them. Every disease
             counts equally. Good for seeing if the model is weak on any disease.
  weighted : same, but diseases with more test rows count more.
  accuracy : share of test rows predicted exactly right.
"""

import json

import joblib
import matplotlib
matplotlib.use("Agg")  # draw to a file, no window needed
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support)

from preprocessing import MODEL_DIR, TEST_SPLIT_PATH, load_bundle


def main():
    bundle = load_bundle()
    split = joblib.load(TEST_SPLIT_PATH)
    model, X_test, y_test = bundle["model"], split["X_test"], split["y_test"]

    y_pred = model.predict(X_test)  # fresh predictions from the saved model
    same_as_saved = bool(np.array_equal(y_pred, split["y_pred"]))

    labels = list(model.classes_)
    accuracy = accuracy_score(y_test, y_pred)
    metrics = {"model": bundle["model_name"], "test_rows": int(len(y_test)),
               "accuracy": float(accuracy)}
    for avg in ("macro", "weighted"):
        p, r, f, _ = precision_recall_fscore_support(y_test, y_pred, average=avg, zero_division=0)
        metrics[f"precision_{avg}"], metrics[f"recall_{avg}"], metrics[f"f1_{avg}"] = float(p), float(r), float(f)

    report = classification_report(y_test, y_pred, labels=labels, zero_division=0)
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    # Most frequent mistakes (off-diagonal cells)
    off = cm.copy()
    np.fill_diagonal(off, 0)
    pairs = [(int(off[i, j]), labels[i], labels[j]) for i, j in zip(*np.nonzero(off))]
    pairs.sort(reverse=True)
    confusions = [f"{n}x  true '{t}' predicted as '{p}'" for n, t, p in pairs[:10]]

    lines = [
        f"Model: {bundle['model_name']}",
        f"Test rows: {len(y_test)}   Diseases: {len(labels)}",
        f"Predictions match those saved at training time: {same_as_saved}",
        "",
        f"Accuracy            : {metrics['accuracy']:.4f}",
        f"Precision (macro)   : {metrics['precision_macro']:.4f}",
        f"Recall    (macro)   : {metrics['recall_macro']:.4f}",
        f"F1-score  (macro)   : {metrics['f1_macro']:.4f}",
        f"Precision (weighted): {metrics['precision_weighted']:.4f}",
        f"Recall    (weighted): {metrics['recall_weighted']:.4f}",
        f"F1-score  (weighted): {metrics['f1_weighted']:.4f}",
        "",
        f"Mistakes: {int((y_test != y_pred).sum())} of {len(y_test)} test rows",
        "Most frequent mistakes: " + ("none" if not confusions else ""),
        *confusions,
        "",
        "Classification report (per disease):",
        report,
    ]
    text = "\n".join(lines)
    print(text)

    (MODEL_DIR / "evaluation_report.txt").write_text(text, encoding="utf-8")
    (MODEL_DIR / "classification_report.txt").write_text(report, encoding="utf-8")
    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    np.savetxt(MODEL_DIR / "confusion_matrix.csv", cm, fmt="%d", delimiter=",",
               header=",".join(labels), comments="")

    # Confusion-matrix picture: each row is shown as a share of that disease's test rows
    row_sums = cm.sum(axis=1, keepdims=True)
    shares = np.divide(cm, row_sums, out=np.zeros_like(cm, dtype=float), where=row_sums > 0)
    size = max(8, len(labels) * 0.32)
    fig, ax = plt.subplots(figsize=(size, size))
    image = ax.imshow(shares, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=90, fontsize=6)
    ax.set_yticklabels(labels, fontsize=6)
    ax.set_xlabel("Predicted disease")
    ax.set_ylabel("True disease")
    ax.set_title(f"Confusion matrix - {bundle['model_name']} (share of each true disease)")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(MODEL_DIR / "confusion_matrix.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved results to {MODEL_DIR}")


if __name__ == "__main__":
    main()
