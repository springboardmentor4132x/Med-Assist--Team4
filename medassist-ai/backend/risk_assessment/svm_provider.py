"""Module 3 -> Module 4: runs the saved LinearSVC (ml/svm/model/svm_model.joblib) in-process.

What this does
  * Loads the trained model ONCE (lazily, on the first prediction request) and reuses it. Importing this file does not
    import scikit-learn/pandas and cannot fail, so the FastAPI app starts even if the model or its libraries are missing.
  * Reads the symptoms from the patient's SAVED symptom assessment (ownership enforced by the symptom source). The client
    never sends symptoms to this code, so a prediction cannot be made for somebody else's or an invented assessment.
  * Cleans and encodes them with Module 3's own functions (ml/svm/preprocessing.py: clean_user_symptoms, predict_top_k).
  * Returns a payload for prediction_adapter.normalize(): the symptom_assessment_id comes from the saved record, so the
    adapter can reject any mismatch.

What the numbers are
  LinearSVC.decision_function returns signed distances from the one-vs-rest hyperplanes. They are RANKING scores, not
  probabilities, and they are returned as `score` with score_type="svm_decision_function", never as `confidence`.
  Turning them into probabilities would need calibration (e.g. CalibratedClassifierCV) that is implemented AND evaluated
  on enough data. The dataset has 304 rows for 41 diseases (about 7 per disease), so that has deliberately not been done.

Failures (missing/corrupt model, version mismatch, unknown symptoms) raise PredictionServiceError with a message that is
safe to show; the service turns it into prediction_status="unavailable". The risk score and emergency check are unaffected.

Configuration (optional): MEDASSIST_SVM_DIR = folder holding preprocessing.py and model/svm_model.joblib
(default: <repo>/ml/svm, found relative to this file).
"""
import hashlib
import importlib.util
import logging
import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .prediction_client import PredictionServiceError
from .types import SCORE_SVM_DECISION

log = logging.getLogger("risk_assessment")

TOP_K = 3
RETRY_AFTER_FAILURE_S = 30.0   # a failed load is not retried on every request, but a fixed file is picked up without a restart
# Module 2 symptom names that mean the same thing as a model symptom spelled differently. Deliberately tiny and exact:
# "fever" is NOT mapped because the model only has high_fever / mild_fever and choosing one would be a guess.
ALIASES = {"diarrhea": "diarrhoea", "shortness_of_breath": "breathlessness", "blurred_vision": "blurred_and_distorted_vision"}


def default_svm_dir() -> Path:
    env = os.getenv("MEDASSIST_SVM_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[2] / "ml" / "svm"


@dataclass(frozen=True)
class LoadedModel:
    bundle: Any
    pre: Any            # the ml/svm/preprocessing module
    version: str        # e.g. "LinearSVC (C=0.1); scikit-learn 1.9.1; sha256:1a2b3c4d5e6f"
    known: frozenset    # symptom names the model understands


_lock = threading.Lock()
_loaded: LoadedModel | None = None
_failed_at: float | None = None
_failed_reason = ""


def _major_minor(v: str) -> tuple[str, str]:
    p = str(v).split(".")
    return p[0], p[1] if len(p) > 1 else ""


def _load(svm_dir: Path) -> LoadedModel:
    pre_path, model_path = svm_dir / "preprocessing.py", svm_dir / "model" / "svm_model.joblib"
    if not pre_path.is_file():
        raise PredictionServiceError("The disease prediction model is not installed.")
    if not model_path.is_file():
        raise PredictionServiceError("The disease prediction model file was not found.")
    try:
        spec = importlib.util.spec_from_file_location("medassist_svm_preprocessing", pre_path)
        pre = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pre)              # Module 3's own code: its paths are relative to ITS file, so any cwd works
        import sklearn
        bundle = pre.load_bundle(model_path)
        model, encoder = bundle["model"], bundle["encoder"]
        if not hasattr(model, "decision_function") or not len(getattr(model, "classes_", [])) or not len(encoder.classes_):
            raise ValueError("model bundle has an unexpected structure")
        saved = bundle.get("sklearn_version")
        if saved and _major_minor(saved) != _major_minor(sklearn.__version__):   # fail closed: unpickling across versions can silently misbehave
            log.error("svm model was trained with scikit-learn %s but %s is installed", saved, sklearn.__version__)
            raise PredictionServiceError("The disease prediction model is incompatible with the installed scikit-learn version.")
        digest = hashlib.sha256(model_path.read_bytes()).hexdigest()[:12]
        version = f"{bundle.get('model_name', 'LinearSVC')}; scikit-learn {sklearn.__version__}; sha256:{digest}"
        return LoadedModel(bundle, pre, version, frozenset(str(s) for s in encoder.classes_))
    except PredictionServiceError:
        raise
    except Exception as e:                        # ImportError, unpickling errors, corrupt file ...: never crash the app
        log.error("svm model could not be loaded (%s)", type(e).__name__)
        raise PredictionServiceError("The disease prediction model could not be loaded.")


def get_model(svm_dir: Path | None = None) -> LoadedModel:
    """Load once and cache. Thread-safe. Raises PredictionServiceError when unavailable."""
    global _loaded, _failed_at, _failed_reason
    if _loaded is not None:
        return _loaded
    with _lock:
        if _loaded is not None:
            return _loaded
        if _failed_at is not None and time.monotonic() - _failed_at < RETRY_AFTER_FAILURE_S:
            raise PredictionServiceError(_failed_reason)
        try:
            _loaded = _load(svm_dir or default_svm_dir())
            _failed_at = None
            log.info("svm model loaded: %s", _loaded.version)
            return _loaded
        except PredictionServiceError as e:
            _failed_at, _failed_reason = time.monotonic(), str(e)
            raise


def reset_cache() -> None:
    """For tests (and for picking up a replaced model file without restarting)."""
    global _loaded, _failed_at, _failed_reason
    with _lock:
        _loaded, _failed_at, _failed_reason = None, None, ""


class SvmPredictionProvider:
    """Implements the PredictionProvider protocol: fetch(user_id, assessment_id) -> raw payload | None."""

    def __init__(self, symptom_source, svm_dir: Path | None = None, top_k: int = TOP_K):
        self.symptoms, self.svm_dir, self.top_k = symptom_source, svm_dir, top_k

    def fetch(self, user_id: int, assessment_id: str):
        sa = self.symptoms.get(user_id, assessment_id)   # only the signed-in patient's own saved assessment, else None
        if sa is None:
            return None
        m = get_model(self.svm_dir)
        try:
            cleaned = m.pre.clean_user_symptoms([s.name for s in sa.symptoms])
        except (TypeError, ValueError):
            raise PredictionServiceError("The saved symptoms could not be read.")
        used, ignored, model_names = [], [], []
        for name in cleaned:
            target = name if name in m.known else ALIASES.get(name)
            if target in m.known:
                used.append(name)
                if target not in model_names:
                    model_names.append(target)
            else:
                ignored.append(name)
        if not model_names:
            raise PredictionServiceError("None of the selected symptoms are recognised by the prediction model.")
        try:
            out = m.pre.predict_top_k(m.bundle, model_names, k=self.top_k)
        except Exception:
            log.warning("svm prediction failed for assessment %s", sa.id)
            raise PredictionServiceError("The disease prediction model could not produce a result.")
        # Deterministic id: the same saved symptoms and the same model give the same id, so identical inputs de-duplicate.
        pid = hashlib.sha256(f"{m.version}|{sa.id}|{','.join(sorted(model_names))}".encode()).hexdigest()[:32]
        return {
            "prediction_id": pid,
            "symptom_assessment_id": str(sa.id),
            "score_type": SCORE_SVM_DECISION,
            "predictions": [{"disease": p["disease"], "score": p["score"]} for p in out["predictions"]],
            "model_version": m.version,
            "used_symptoms": used,
            "ignored_symptoms": ignored,
        }
