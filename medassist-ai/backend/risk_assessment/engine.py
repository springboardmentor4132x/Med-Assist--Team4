"""Pure orchestration (no DB, no HTTP). The engine consumes normalized inputs only."""
from . import config, emergency, explain, scoring, severity as sev
from .types import SCORE_PROBABILITY, Assessment, HistoryItem, PredictionResult, SymptomAssessment, dedupe, sanitize


def assess(sa: SymptomAssessment, history: list[HistoryItem] | None, pred: PredictionResult) -> Assessment:
    raw = sanitize(sa.symptoms)
    flag, reasons = emergency.detect(raw)                         # first, on EVERY entry, independent of everything else
    symptoms = dedupe(raw)
    severity = sev.evaluate(symptoms, history)
    score, contributing, unavailable = scoring.compute(symptoms, severity.level, history)
    category = scoring.categorize(score)
    text, guidance = explain.build(severity, score, category, reasons, contributing, unavailable, pred)
    summary = None
    if pred.status == "available" and pred.prediction:
        pr = pred.prediction
        # A decision score is reported as `score` and labelled by score_type; only a real probability is called `confidence`.
        key = "confidence" if pr.score_kind == SCORE_PROBABILITY else "score"
        summary = {"prediction_id": pr.prediction_id, "model_version": pr.model_version, "is_fixture": pr.is_fixture,
                   "score_type": pr.score_kind, "top": [{"disease": d, key: c} for d, c in pr.items[:3]],
                   "used_symptoms": list(pr.used_symptoms), "ignored_symptoms": list(pr.ignored_symptoms), "used_in_score": False}
    elif pred.error:
        summary = {"error": pred.error}
    return Assessment(severity.level, severity.basis, score, category, flag, reasons, contributing, unavailable, text, guidance,
                      pred.status, summary, "complete" if score is not None else "incomplete", config.METHODOLOGY_VERSION)
