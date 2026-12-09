"""Boundary between Module 3 and Module 4. The engine only ever sees a normalized PredictionResult.

Two payload kinds are accepted, selected by the payload's `score_type`:
  * "probability" (default when absent): each item has `confidence`, a number in [0, 1].
  * "svm_decision_function": each item has `score`, any finite number. This is a raw SVM decision value. It is NOT a
    probability and is never converted into one here (that would need a calibration that has been implemented and
    evaluated; none exists yet).
Anything else is rejected as invalid. If Module 3's field names change, edit FIELD_MAP (and nothing else)."""
import math

from .types import SCORE_PROBABILITY, SCORE_SVM_DECISION, Prediction, PredictionResult

FIELD_MAP = {  # internal name -> field name in the incoming payload
    "prediction_id": "prediction_id", "symptom_assessment_id": "symptom_assessment_id", "predictions": "predictions",
    "disease": "disease", "confidence": "confidence", "score": "score", "score_type": "score_type",
    "model_version": "model_version", "used_symptoms": "used_symptoms", "ignored_symptoms": "ignored_symptoms",
}
MAX_ITEMS = 10
MAX_NAMES = 60


class _Bad(Exception):
    pass


def _number(v) -> bool:
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)


def _names(raw, key) -> tuple[str, ...]:
    v = raw.get(key)
    if v is None:
        return ()
    if not isinstance(v, list) or len(v) > MAX_NAMES or not all(isinstance(x, str) and 0 < len(x) <= 100 for x in v):
        raise _Bad("A symptom list in the prediction is malformed.")
    return tuple(v)


def normalize(raw, expected_assessment_id: str, field_map: dict = FIELD_MAP) -> PredictionResult:
    if raw is None:
        return PredictionResult("unavailable")
    try:
        if not isinstance(raw, dict):
            raise _Bad("Prediction payload is not an object.")
        pid, sid = raw.get(field_map["prediction_id"]), raw.get(field_map["symptom_assessment_id"])
        if not isinstance(pid, str) or not pid.strip():
            raise _Bad("Missing or invalid prediction id.")
        if not isinstance(sid, str) or not sid.strip():
            raise _Bad("Missing or invalid symptom assessment reference.")
        if sid != expected_assessment_id:   # never read further: it belongs to another assessment
            return PredictionResult("mismatched", error="Prediction refers to a different symptom assessment and was rejected.")
        kind = raw.get(field_map["score_type"], SCORE_PROBABILITY)
        if kind not in (SCORE_PROBABILITY, SCORE_SVM_DECISION):
            raise _Bad("The prediction score type is not recognised.")
        items = raw.get(field_map["predictions"])
        if not isinstance(items, list) or not items or len(items) > MAX_ITEMS:
            raise _Bad("Prediction list is missing, empty or too long.")
        parsed = []
        for it in items:
            if not isinstance(it, dict):
                raise _Bad("A prediction entry is malformed.")
            d = it.get(field_map["disease"])
            if not isinstance(d, str) or not d.strip():
                raise _Bad("A prediction has no disease name.")
            if kind == SCORE_PROBABILITY:
                c = it.get(field_map["confidence"])
                if not _number(c) or not 0 <= c <= 1:
                    raise _Bad("A prediction confidence is not a number between 0 and 1.")
            else:
                c = it.get(field_map["score"])
                if not _number(c):
                    raise _Bad("A prediction score is not a finite number.")
            parsed.append((d.strip(), float(c)))
        mv = raw.get(field_map["model_version"])
        return PredictionResult("available", Prediction(
            pid, sid, tuple(parsed), mv if isinstance(mv, str) else None, is_fixture=bool(raw.get("_fixture")),
            score_kind=kind, used_symptoms=_names(raw, field_map["used_symptoms"]),
            ignored_symptoms=_names(raw, field_map["ignored_symptoms"])))
    except _Bad as e:
        return PredictionResult("invalid", error=str(e))
