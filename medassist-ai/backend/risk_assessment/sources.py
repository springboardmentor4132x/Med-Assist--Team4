"""Providers for data owned by OTHER modules (Module 1 medical history, Module 2 symptom assessments, Module 3 predictions)."""
import logging
import os
import re
from typing import Protocol
from sqlalchemy import inspect, select, text
from .host import SymptomAssessmentRow
from .types import HistoryItem, Symptom, SymptomAssessment

log = logging.getLogger("risk_assessment")


class ModuleNotConfigured(Exception):
    pass


# The host app's Medical History table (read-only; Module 4 never writes to it). Values are read as lower-case text.
# Verified against app/models.py MedicalRecord: record_type is condition|allergy|medication|surgery|other and
# status is active|chronic|resolved.
HISTORY_MAPPING = {"table": "medical_records", "user_id": "patient_id", "name": "title", "category": "record_type", "status": "status"}
assert all(re.fullmatch(r"[a-z_][a-z0-9_]*", v) for v in HISTORY_MAPPING.values()), "mapping must be plain identifiers"


class HistorySource(Protocol):
    def get(self, db, user_id: int) -> list[HistoryItem] | None:
        """None = history could not be read (UNKNOWN). [] = readable, nothing on file."""


class SqlHistorySource:
    def get(self, db, user_id):
        m = HISTORY_MAPPING
        try:
            if not inspect(db.get_bind()).has_table(m["table"]):
                return None
            rows = db.execute(text(f'SELECT {m["name"]}, {m["category"]}, {m["status"]} FROM {m["table"]} WHERE {m["user_id"]} = :u'),
                              {"u": user_id}).all()
        except Exception:
            db.rollback()
            log.warning("medical history could not be read; treating it as unavailable")
            return None
        items = []
        for n, c, st in rows:
            cat, status = str(c).lower().rsplit(".", 1)[-1], str(st).lower().rsplit(".", 1)[-1]
            if status == "chronic":
                # The host stores "chronic" as a STATUS; the risk engine expects category="chronic" + status="active".
                # Translated here, at the boundary, so the engine and its methodology stay unchanged.
                cat, status = "chronic", "active"
            items.append(HistoryItem(str(n), cat, status))
        return items


class SymptomSource(Protocol):
    def get(self, user_id: int, assessment_id: str) -> SymptomAssessment | None:
        """Return the assessment ONLY if it belongs to user_id, else None."""


class PredictionProvider(Protocol):
    def fetch(self, user_id: int, assessment_id: str) -> dict | None:
        """Return Module 3's raw payload (any shape; the adapter validates it) or None when unavailable."""


class SqlSymptomSource:
    """Module 2's saved symptom assessments (read-only). Returns an assessment ONLY if it belongs to user_id.
    Module 2 ids are integers; Module 4 carries them as strings, so only canonical digits are accepted ('012' -> not found)
    to keep the id the adapter compares identical to the id that was asked for."""

    def __init__(self, db):
        self.db = db

    def get(self, user_id, assessment_id):
        if not isinstance(assessment_id, str) or not re.fullmatch(r"[1-9][0-9]{0,17}", assessment_id):
            return None
        row = self.db.scalar(select(SymptomAssessmentRow).where(SymptomAssessmentRow.id == int(assessment_id),
                                                                SymptomAssessmentRow.user_id == user_id))
        if row is None:
            return None
        names = [n for n in (row.selected_symptoms or []) if isinstance(n, str) and n.strip()]
        return SymptomAssessment(str(row.id), row.user_id, tuple(Symptom(n) for n in names))   # Module 2 stores no intensity/duration


class NotConfiguredSymptomSource:
    # INTEGRATION: implement SymptomSource against the real Symptom Analysis (Module 2) table/service, mapping its
    # fields to Symptom(name, intensity 1-10 or None, duration_days or None), and filtering by user_id.
    def get(self, user_id, assessment_id):
        raise ModuleNotConfigured("The Symptom Analysis source is not connected yet.")


class UnavailablePredictionProvider:
    # Kept as a safe explicit "no predictions" provider (not used by default: the router uses SvmPredictionProvider).
    def fetch(self, user_id, assessment_id):
        return None


def fixtures_enabled() -> bool:
    return os.getenv("RISK_ENABLE_FIXTURES") == "1"


# ---- DEVELOPMENT FIXTURES: NOT PRODUCTION DATA. Only active when RISK_ENABLE_FIXTURES=1. Owner is user 1. ----
_S = Symptom
FIXTURES = {
    "demo-mild": ("Mild cold", (_S("cough", 2, 3), _S("sore throat", 3, 3))),
    "demo-moderate": ("Fever and fatigue", (_S("fever", 5, 4), _S("headache", 5, 4), _S("fatigue", 4, 10), _S("nausea", 4, 2))),
    "demo-chest-pain": ("Severe chest pain", (_S("chest pain", 8, 1), _S("sweating", 5, 1))),
    "demo-sparse": ("Cough, no details", (_S("cough"),)),
    "demo-with-prediction": ("With a prediction (fixture)", (_S("fever", 6, 5), _S("cough", 5, 5), _S("fatigue", 5, 5))),
    "demo-bad-prediction": ("Malformed prediction", (_S("cough", 3, 2),)),
    "demo-wrong-prediction": ("Prediction for another assessment", (_S("cough", 3, 2),)),
}
_PRED = {
    "demo-with-prediction": {"prediction_id": "fixture-p1", "symptom_assessment_id": "demo-with-prediction", "_fixture": True,
                             "predictions": [{"disease": "Example Disease A", "confidence": 0.72}], "model_version": "FIXTURE-NOT-FOR-PRODUCTION"},
    "demo-bad-prediction": {"prediction_id": "fixture-p2", "symptom_assessment_id": "demo-bad-prediction", "predictions": [{"disease": "X", "confidence": 7}]},
    "demo-wrong-prediction": {"prediction_id": "fixture-p3", "symptom_assessment_id": "someone-elses-assessment", "predictions": [{"disease": "X", "confidence": 0.5}]},
}


class FixtureSymptomSource:
    def get(self, user_id, assessment_id):
        f = FIXTURES.get(assessment_id)
        return SymptomAssessment(assessment_id, 1, f[1]) if f and user_id == 1 else None


class FixturePredictionProvider:
    def fetch(self, user_id, assessment_id):
        return _PRED.get(assessment_id)
