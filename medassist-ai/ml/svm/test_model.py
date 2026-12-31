"""Task E - check that the SAVED model and preprocessing work together.

Run:  .\\.venv\\Scripts\\python.exe test_model.py

Each check prints PASS or FAIL. The script exits with an error code if any check fails.

REMINDER: this is an educational demo. Predictions are NOT medical diagnoses.
"""

import sys

import joblib
import numpy as np

from preprocessing import MODEL_PATH, TEST_SPLIT_PATH, load_bundle, predict_top_k

results = []


def check(name, condition, detail=""):
    results.append(bool(condition))
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f"  ->  {detail}" if detail else ""))


def expect_error(name, error_type, func):
    """PASS if func() raises the expected kind of error."""
    try:
        func()
    except error_type as err:
        check(name, True, f"{error_type.__name__}: {err}")
    except Exception as err:  # wrong kind of error
        check(name, False, f"expected {error_type.__name__} but got {type(err).__name__}: {err}")
    else:
        check(name, False, "no error was raised")


def main():
    print("Educational demo only - not a medical diagnosis.\n")

    # 1. Loading
    bundle = load_bundle()
    split = joblib.load(TEST_SPLIT_PATH)
    check("Saved model loads", "model" in bundle and "encoder" in bundle,
          f"{bundle['model_name']}, {len(bundle['symptoms'])} symptoms, {len(bundle['diseases'])} diseases")

    # 2. Reloading gives identical predictions to the ones saved at training time
    reloaded = joblib.load(MODEL_PATH)
    again = reloaded["model"].predict(split["X_test"])
    check("Reloaded model gives the same predictions as at training time",
          np.array_equal(again, split["y_pred"]), f"{len(again)} test rows compared")

    # 3. Unseen test record -> prediction through the SAME preprocessing used in production
    symptoms = split["test_symptoms"][0]
    true_label = split["y_test"][0]
    out = predict_top_k(bundle, symptoms, k=3)
    top = out["predictions"]
    check("Predicts an unseen test record",
          len(top) == 3 and all(p["disease"] in bundle["diseases"] for p in top),
          f"symptoms={symptoms} | true='{true_label}' | top-3={[p['disease'] for p in top]}")
    check("Top-3 are sorted from highest to lowest score",
          all(top[i]["score"] >= top[i + 1]["score"] for i in range(len(top) - 1)))

    # 4. Symptom names with messy spacing/case give the same answer as clean ones
    messy = [f"  {s.upper().replace('_', ' ')} " for s in symptoms]
    out_messy = predict_top_k(bundle, messy, k=3)
    check("Messy spacing / upper case is cleaned", out_messy["predictions"] == top)

    # 5. Missing or empty symptoms
    mixed = [None, "", "   "] + list(symptoms)
    out_mixed = predict_top_k(bundle, mixed, k=1)
    check("Blank / None entries are skipped",
          out_mixed["used_symptoms"] == out["used_symptoms"])
    expect_error("Empty list is rejected", ValueError, lambda: predict_top_k(bundle, []))
    expect_error("List of only blanks is rejected", ValueError, lambda: predict_top_k(bundle, [None, "", "  "]))

    # 6. Invalid input
    expect_error("Text instead of a list is rejected", TypeError, lambda: predict_top_k(bundle, "fever"))
    expect_error("Number instead of a list is rejected", TypeError, lambda: predict_top_k(bundle, 42))
    expect_error("Non-text item in the list is rejected", TypeError, lambda: predict_top_k(bundle, ["fever", 5]))
    expect_error("Only unknown symptoms is rejected", ValueError,
                 lambda: predict_top_k(bundle, ["not_a_real_symptom"]))
    out_unknown = predict_top_k(bundle, list(symptoms) + ["not_a_real_symptom"], k=1)
    check("Unknown symptom mixed with known ones is ignored and reported",
          out_unknown["ignored_symptoms"] == ["not_a_real_symptom"])

    # 7. Duplicates in the input do not change the result
    out_dup = predict_top_k(bundle, list(symptoms) + list(symptoms), k=3)
    check("Repeated symptoms do not change the result", out_dup["predictions"] == top)

    passed, total = sum(results), len(results)
    print(f"\n{passed} of {total} checks passed.")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
