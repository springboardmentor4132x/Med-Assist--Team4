"""Module 3 (SVM) -> Module 4 (risk assessment) integration tests.

Run from the backend folder (needs the packages in requirements.txt; no running server and no PostgreSQL):
    python -m unittest discover -s tests -v          (or:  python -m pytest tests -v)

They use the REAL trained model (ml/svm/model/svm_model.joblib) and an in-memory SQLite database with the host app's
real tables. They do not use fixtures. Clinical accuracy is NOT tested here (nothing in this project is clinically validated).
"""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.setdefault("DATABASE_URL", "sqlite://")   # app.database builds its engine at import time; nothing connects to PostgreSQL

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import MedicalRecord, SymptomAssessment as SymptomAssessmentRow, User
from risk_assessment import emergency, engine, service, sources, svm_provider
from risk_assessment.models import RiskAssessment
from risk_assessment.prediction_adapter import normalize
from risk_assessment.prediction_client import PredictionServiceError
from risk_assessment.types import PredictionResult, Symptom, SymptomAssessment


class FakeSymptoms:
    """A symptom source with one assessment, '7', owned by user 1."""
    def __init__(self, names, owner=1, sid="7"):
        self.sa, self.owner = SymptomAssessment(sid, owner, tuple(Symptom(n) for n in names)), owner

    def get(self, user_id, assessment_id):
        return self.sa if (user_id == self.owner and assessment_id == self.sa.id) else None


FEVER_SET = ["headache", "nausea", "vomiting", "fatigue", "chills"]   # all known to the model


class SvmProviderTests(unittest.TestCase):
    def setUp(self):
        svm_provider.reset_cache()

    def test_returns_decision_scores_that_the_adapter_accepts(self):
        raw = svm_provider.SvmPredictionProvider(FakeSymptoms(FEVER_SET)).fetch(1, "7")
        self.assertEqual(raw["score_type"], "svm_decision_function")
        self.assertTrue(all("score" in p and "confidence" not in p for p in raw["predictions"]))
        res = normalize(raw, "7")
        self.assertEqual(res.status, "available")
        self.assertEqual(len(res.prediction.items), 3)
        scores = [v for _, v in res.prediction.items]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(res.prediction.symptom_assessment_id, "7")
        self.assertEqual(res.prediction.score_kind, "svm_decision_function")

    def test_model_is_loaded_once_and_reused(self):
        a = svm_provider.get_model()
        b = svm_provider.get_model()
        self.assertIs(a, b)

    def test_other_patients_assessment_is_never_predicted(self):
        provider = svm_provider.SvmPredictionProvider(FakeSymptoms(FEVER_SET, owner=1))
        self.assertIsNone(provider.fetch(2, "7"))               # not the owner
        self.assertEqual(normalize(provider.fetch(2, "7"), "7").status, "unavailable")
        self.assertIsNone(provider.fetch(1, "8"))               # no such assessment

    def test_payload_for_another_assessment_is_rejected_by_the_adapter(self):
        raw = svm_provider.SvmPredictionProvider(FakeSymptoms(FEVER_SET)).fetch(1, "7")
        self.assertEqual(normalize(raw, "999").status, "mismatched")

    def test_unknown_symptoms_are_ignored_and_reported(self):
        raw = svm_provider.SvmPredictionProvider(FakeSymptoms(FEVER_SET + ["fever", "ear_pain"])).fetch(1, "7")
        self.assertEqual(sorted(raw["ignored_symptoms"]), ["ear_pain", "fever"])
        self.assertEqual(sorted(raw["used_symptoms"]), sorted(FEVER_SET))

    def test_only_unknown_symptoms_means_unavailable_not_a_guess(self):
        provider = svm_provider.SvmPredictionProvider(FakeSymptoms(["fever", "ear_pain"]))
        with self.assertRaises(PredictionServiceError):
            provider.fetch(1, "7")

    def test_exact_aliases_are_used(self):
        raw = svm_provider.SvmPredictionProvider(FakeSymptoms(["diarrhea", "shortness_of_breath", "fatigue"])).fetch(1, "7")
        self.assertEqual(raw["ignored_symptoms"], [])
        self.assertEqual(sorted(raw["used_symptoms"]), ["diarrhea", "fatigue", "shortness_of_breath"])

    def test_missing_model_gives_a_safe_error_and_does_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            provider = svm_provider.SvmPredictionProvider(FakeSymptoms(FEVER_SET), svm_dir=Path(d))
            with self.assertRaises(PredictionServiceError) as cm:
                provider.fetch(1, "7")
            self.assertNotIn(d, str(cm.exception))             # no file paths leak to the client

    def test_corrupt_model_gives_a_safe_error(self):
        with tempfile.TemporaryDirectory() as d:
            real = svm_provider.default_svm_dir()
            (Path(d) / "model").mkdir()
            (Path(d) / "preprocessing.py").write_text((real / "preprocessing.py").read_text())
            (Path(d) / "model" / "svm_model.joblib").write_bytes(b"not a model")
            with self.assertRaises(PredictionServiceError):
                svm_provider.SvmPredictionProvider(FakeSymptoms(FEVER_SET), svm_dir=Path(d)).fetch(1, "7")


class AdapterTests(unittest.TestCase):
    def good(self, **kw):
        base = {"prediction_id": "p", "symptom_assessment_id": "7", "score_type": "svm_decision_function",
                "predictions": [{"disease": "Flu", "score": -0.3}]}
        base.update(kw)
        return base

    def test_negative_scores_are_valid_decision_values(self):
        self.assertEqual(normalize(self.good(), "7").status, "available")

    def test_bad_payloads_are_invalid(self):
        for bad in (self.good(score_type="percent"), self.good(predictions=[{"disease": "X", "score": float("nan")}]),
                    self.good(predictions=[{"disease": "X", "score": True}]), self.good(predictions=[{"disease": "X"}]),
                    self.good(predictions=[]), self.good(used_symptoms="fever"), "not a dict"):
            self.assertEqual(normalize(bad, "7").status, "invalid", bad)

    def test_probability_payloads_still_work_and_still_must_be_0_to_1(self):
        p = {"prediction_id": "p", "symptom_assessment_id": "7", "predictions": [{"disease": "X", "confidence": 0.5}]}
        self.assertEqual(normalize(p, "7").status, "available")
        p["predictions"][0]["confidence"] = 7
        self.assertEqual(normalize(p, "7").status, "invalid")


class EngineTests(unittest.TestCase):
    SA = SymptomAssessment("7", 1, (Symptom("headache", 5, 3), Symptom("fatigue", 4, 3)))

    def test_prediction_never_changes_the_risk_score(self):
        raw = svm_provider.SvmPredictionProvider(FakeSymptoms(["headache", "fatigue"])).fetch(1, "7")
        with_pred = engine.assess(self.SA, [], normalize(raw, "7"))
        without = engine.assess(self.SA, [], PredictionResult("unavailable"))
        self.assertEqual((with_pred.risk_score, with_pred.risk_category, with_pred.severity_level),
                         (without.risk_score, without.risk_category, without.severity_level))
        top = with_pred.prediction_summary["top"]
        self.assertEqual(with_pred.prediction_summary["score_type"], "svm_decision_function")
        self.assertTrue(all("score" in t and "confidence" not in t for t in top))
        self.assertIs(with_pred.prediction_summary["used_in_score"], False)
        self.assertNotIn("confidence", with_pred.explanation.lower())


class DatabaseIntegrationTests(unittest.TestCase):
    """Real host tables on SQLite: Module 2 source, Module 1 history, and the whole service flow."""

    def setUp(self):
        svm_provider.reset_cache()
        self.eng = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.eng)
        self.db = Session(self.eng)
        for uid in (1, 2):
            self.db.add(User(id=uid, full_name=f"P{uid}", email=f"p{uid}@x.io", hashed_password="x", age=30, gender="other"))
        self.db.add_all([SymptomAssessmentRow(id=1, user_id=1, selected_symptoms=FEVER_SET),
                         SymptomAssessmentRow(id=2, user_id=2, selected_symptoms=["cough", "fatigue"]),
                         SymptomAssessmentRow(id=3, user_id=1, selected_symptoms=["chest_pain", "sweating"])])
        self.db.add_all([MedicalRecord(patient_id=1, record_type="condition", title="Diabetes", status="chronic"),
                         MedicalRecord(patient_id=1, record_type="allergy", title="Peanuts", status="active"),
                         MedicalRecord(patient_id=1, record_type="condition", title="Old flu", status="resolved"),
                         MedicalRecord(patient_id=2, record_type="condition", title="Other patient", status="chronic")])
        self.db.commit()
        self.src = sources.SqlSymptomSource(self.db)

    def tearDown(self):
        self.db.close()

    def run_create(self, user_id, sid, provider=None, details=()):
        provider = provider or svm_provider.SvmPredictionProvider(self.src)
        return service.create(self.db, user_id, sid, self.src, provider, sources.SqlHistorySource(), details)

    def test_symptom_source_enforces_ownership_and_canonical_ids(self):
        self.assertEqual([s.name for s in self.src.get(1, "1").symptoms], FEVER_SET)
        self.assertIsNone(self.src.get(1, "2"))        # belongs to patient 2
        self.assertIsNone(self.src.get(1, "01"))
        self.assertIsNone(self.src.get(1, "1; DROP TABLE users"))
        self.assertIsNone(self.src.get(1, "999"))

    def test_history_is_read_for_this_patient_only_and_chronic_is_translated(self):
        items = {h.name: (h.category, h.status) for h in sources.SqlHistorySource().get(self.db, 1)}
        self.assertEqual(items, {"Diabetes": ("chronic", "active"), "Peanuts": ("allergy", "active"),
                                 "Old flu": ("condition", "resolved")})

    def test_end_to_end_uses_the_saved_symptoms_and_stores_scores_not_confidence(self):
        row, created = self.run_create(1, "1")
        self.assertTrue(created)
        self.assertEqual(row.prediction_status, "available")
        self.assertEqual(row.symptom_assessment_id, "1")
        self.assertEqual(row.prediction_summary["score_type"], "svm_decision_function")
        self.assertTrue(all("confidence" not in t for t in row.prediction_summary["top"]))
        again, created2 = self.run_create(1, "1")      # identical inputs: same row, nothing duplicated
        self.assertFalse(created2)
        self.assertEqual(again.assessment_id, row.assessment_id)

    def test_another_patients_assessment_is_not_found(self):
        with self.assertRaises(service.NotFound):
            self.run_create(1, "2")

    def test_emergency_is_checked_before_and_independently_of_the_prediction(self):
        class MustNotBeCalled:
            def fetch(self, *a):
                raise AssertionError("Module 3 was called for an emergency assessment")
        row, _ = self.run_create(1, "3", provider=MustNotBeCalled())   # chest_pain, intensity not reported -> emergency
        self.assertTrue(row.emergency_flag)
        self.assertEqual(row.prediction_status, "unavailable")

    def test_model_failure_does_not_break_the_risk_assessment(self):
        with tempfile.TemporaryDirectory() as d:
            provider = svm_provider.SvmPredictionProvider(self.src, svm_dir=Path(d))
            row, _ = self.run_create(1, "1", provider=provider, details=[NS(name="headache", intensity=5, duration_days=3)])
        self.assertEqual(row.prediction_status, "unavailable")
        self.assertIsNotNone(row.risk_score)
        self.assertIn("error", row.prediction_summary)

    def test_details_are_validated_against_the_saved_symptoms(self):
        with self.assertRaises(service.InvalidDetails):
            self.run_create(1, "1", details=[NS(name="fever", intensity=5, duration_days=None)])      # not saved
        with self.assertRaises(service.InvalidDetails):
            self.run_create(1, "1", details=[NS(name="headache", intensity=5, duration_days=None)] * 2)

    def test_blank_details_mean_not_provided_and_entered_details_change_the_result(self):
        sparse, _ = self.run_create(1, "1")
        self.assertEqual(sparse.severity_level, "UNKNOWN")
        self.assertIsNone(sparse.risk_score)
        detailed, _ = self.run_create(1, "1", details=[NS(name="headache", intensity=8, duration_days=10)])
        self.assertEqual(detailed.severity_level, "SEVERE")
        self.assertIsNotNone(detailed.risk_score)
        self.assertNotEqual(sparse.assessment_id, detailed.assessment_id)

    def test_reported_low_intensity_chest_pain_follows_the_existing_rule(self):
        # Existing (unchanged) rule: chest pain is an emergency at intensity >= 7 or when intensity is not reported.
        low, _ = self.run_create(1, "3", details=[NS(name="chest_pain", intensity=3, duration_days=1)])
        self.assertFalse(low.emergency_flag)
        high, _ = self.run_create(1, "3", details=[NS(name="chest_pain", intensity=8, duration_days=1)])
        self.assertTrue(high.emergency_flag)


if __name__ == "__main__":
    unittest.main()
