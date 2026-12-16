import os
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite://")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import MedicalRecord, SymptomAssessment, User
from app.security import create_access_token
from risk_assessment.models import RiskAssessment
from treatment_recommendation.knowledge_base import ensure_seeded


class Module5RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.eng = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.eng)
        self.db = Session(self.eng)

        self.u1 = User(id=1, full_name="Rahul", email="rahul@test.com", hashed_password="x", age=28, gender="male", role="patient")
        self.u2 = User(id=2, full_name="Other", email="other@test.com", hashed_password="x", age=32, gender="female", role="patient")
        self.db.add_all([self.u1, self.u2])

        self.db.add(SymptomAssessment(id=10, user_id=1, selected_symptoms=["cough", "sore_throat", "fatigue"]))
        self.db.add(SymptomAssessment(id=11, user_id=1, selected_symptoms=["chest_pain", "sweating"]))
        self.db.add(MedicalRecord(patient_id=1, record_type="condition", title="Asthma", status="chronic"))

        # Low-risk respiratory assessment with clear SVM decision score
        self.ra_low = RiskAssessment(
            assessment_id="ra-low-1",
            user_id=1,
            symptom_assessment_id="10",
            severity_level="MILD",
            risk_score=25,
            risk_category="LOW",
            emergency_flag=False,
            emergency_reasons=[],
            risk_factors={"contributing": [], "unavailable": []},
            explanation="Low risk.",
            guidance=["Monitor symptoms."],
            prediction_status="available",
            prediction_summary={
                "score_type": "svm_decision_function",
                "top": [
                    {"disease": "Common Cold", "score": 0.85},
                    {"disease": "Allergy", "score": 0.12},
                ],
            },
            assessment_status="complete",
            methodology_version="proto-0.1.0",
            input_fingerprint="fp-low-1",
        )

        # High-risk assessment with close/uncertain SVM scores
        self.ra_high_uncertain = RiskAssessment(
            assessment_id="ra-high-2",
            user_id=1,
            symptom_assessment_id="10",
            severity_level="SEVERE",
            risk_score=74,
            risk_category="HIGH",
            emergency_flag=False,
            emergency_reasons=[],
            risk_factors={"contributing": [], "unavailable": []},
            explanation="High risk.",
            guidance=["Contact a doctor soon."],
            prediction_status="available",
            prediction_summary={
                "score_type": "svm_decision_function",
                "top": [
                    {"disease": "Pneumonia", "score": 0.18},
                    {"disease": "Bronchial Asthma", "score": 0.14},
                ],
            },
            assessment_status="complete",
            methodology_version="proto-0.1.0",
            input_fingerprint="fp-high-2",
        )

        # Emergency assessment
        self.ra_emergency = RiskAssessment(
            assessment_id="ra-emerg-3",
            user_id=1,
            symptom_assessment_id="11",
            severity_level="SEVERE",
            risk_score=85,
            risk_category="CRITICAL",
            emergency_flag=True,
            emergency_reasons=[{"rule_id": "severe_chest_pain", "label": "Severe chest pain", "symptom": "chest_pain", "basis": "severe"}],
            risk_factors={"contributing": [], "unavailable": []},
            explanation="Emergency.",
            guidance=["Seek immediate emergency care."],
            prediction_status="unavailable",
            prediction_summary={"error": "Skipped"},
            assessment_status="complete",
            methodology_version="proto-0.1.0",
            input_fingerprint="fp-emerg-3",
        )

        self.db.add_all([self.ra_low, self.ra_high_uncertain, self.ra_emergency])
        self.db.commit()
        ensure_seeded(self.db)

        def override_get_db():
            try:
                yield self.db
            finally:
                pass

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        self.headers_u1 = {"Authorization": f"Bearer {create_access_token(1, 'patient')}"}
        self.headers_u2 = {"Authorization": f"Bearer {create_access_token(2, 'patient')}"}

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def test_generate_four_categories_and_deduplicate(self):
        res1 = self.client.post("/api/recommendations/generate", json={"risk_assessment_id": "ra-low-1"}, headers=self.headers_u1)
        self.assertEqual(res1.status_code, 201)
        body = res1.json()
        self.assertEqual(body["condition_group"], "respiratory")
        self.assertFalse(body["prediction_uncertain"])
        recs = body["recommendations"]
        self.assertTrue(len(recs["healthcare_recommendations"]) > 0)
        self.assertTrue(len(recs["preventive_care"]) > 0)
        self.assertTrue(len(recs["lifestyle_advice"]) > 0)
        self.assertTrue(len(recs["follow_up_guidance"]) > 0)
        # Active medical history (Asthma) should be reflected in follow-up
        self.assertTrue(any("Asthma" in item["text"] for item in recs["follow_up_guidance"]))

        # Second call returns 200 OK with same bundle ID (no duplicates)
        res2 = self.client.post("/api/recommendations/generate", json={"risk_assessment_id": "ra-low-1"}, headers=self.headers_u1)
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.json()["id"], body["id"])

    def test_uncertain_svm_scores_and_high_risk_followup(self):
        res = self.client.post("/api/recommendations/generate", json={"risk_assessment_id": "ra-high-2"}, headers=self.headers_u1)
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertTrue(body["prediction_uncertain"])
        self.assertIn("not a confirmed diagnosis", body["uncertainty_note"].lower())
        self.assertTrue(any("24 hours" in item["text"] for item in body["recommendations"]["follow_up_guidance"]))

    def test_emergency_assessment_suppresses_self_care(self):
        res = self.client.post("/api/recommendations/generate", json={"risk_assessment_id": "ra-emerg-3"}, headers=self.headers_u1)
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertTrue(body["emergency_priority"])
        self.assertEqual(body["recommendations"]["preventive_care"], [])
        self.assertEqual(body["recommendations"]["lifestyle_advice"], [])
        self.assertTrue(any("emergency" in item["text"].lower() for item in body["recommendations"]["follow_up_guidance"]))

    def test_cross_user_access_blocked(self):
        self.client.post("/api/recommendations/generate", json={"risk_assessment_id": "ra-low-1"}, headers=self.headers_u1)
        res = self.client.get("/api/recommendations/ra-low-1", headers=self.headers_u2)
        self.assertEqual(res.status_code, 404)

    def test_symptom_assessment_id_fallback_resolution(self):
        res = self.client.post("/api/recommendations/generate", json={"symptom_assessment_id": "10"}, headers=self.headers_u1)
        self.assertIn(res.status_code, (200, 201))
        self.assertEqual(res.json()["symptom_assessment_id"], "10")


if __name__ == "__main__":
    unittest.main()