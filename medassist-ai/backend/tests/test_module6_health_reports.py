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
from health_reports.models import HealthReport
from risk_assessment.models import RiskAssessment
from treatment_recommendation.knowledge_base import ensure_seeded
from treatment_recommendation.service import generate_or_get as generate_recommendations


class Module6HealthReportsTests(unittest.TestCase):
    def setUp(self):
        self.eng = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.eng)
        self.db = Session(self.eng)

        self.u1 = User(
            id=1, full_name="Rahul", email="rahul@test.com", hashed_password="x", age=28, gender="male", blood_group="O+", role="patient"
        )
        self.u2 = User(
            id=2, full_name="Priya", email="priya@test.com", hashed_password="x", age=30, gender="female", role="patient"
        )
        self.doctor = User(
            id=3, full_name="Dr. Rao", email="rao@test.com", hashed_password="x", age=45, gender="male", role="doctor"
        )
        self.db.add_all([self.u1, self.u2, self.doctor])

        self.db.add(SymptomAssessment(id=101, user_id=1, selected_symptoms=["fever", "headache", "body_pain"]))
        self.db.add(SymptomAssessment(id=102, user_id=1, selected_symptoms=["cough", "fatigue"]))
        self.db.add(MedicalRecord(patient_id=1, record_type="condition", title="Mild Asthma", status="chronic"))

        # Assessment 1: complete with Module 3 prediction + Module 5 recommendations
        self.ra_complete = RiskAssessment(
            assessment_id="ra-complete-101",
            user_id=1,
            symptom_assessment_id="101",
            prediction_reference_id="pred-101",
            severity_level="MODERATE",
            risk_score=48,
            risk_category="MODERATE",
            emergency_flag=False,
            emergency_reasons=[],
            risk_factors={"contributing": [{"key": "symptom_severity", "label": "Symptom severity", "contribution": 24}], "unavailable": []},
            explanation="Moderate risk score based on reported symptoms.",
            guidance=["Book an appointment with a healthcare professional in the coming days."],
            prediction_status="available",
            prediction_summary={
                "score_type": "svm_decision_function",
                "model_version": "LinearSVC (C=0.1)",
                "top": [
                    {"disease": "Dengue", "score": 0.64},
                    {"disease": "Typhoid", "score": 0.21},
                ],
                "used_symptoms": ["headache", "body_pain"],
                "ignored_symptoms": ["fever"],
            },
            assessment_status="complete",
            methodology_version="proto-0.1.0",
            input_fingerprint="fp-101",
        )

        # Assessment 2: unavailable Module 3 prediction and no Module 5 bundle generated
        self.ra_partial = RiskAssessment(
            assessment_id="ra-partial-102",
            user_id=1,
            symptom_assessment_id="102",
            prediction_reference_id=None,
            severity_level="MILD",
            risk_score=20,
            risk_category="LOW",
            emergency_flag=False,
            emergency_reasons=[],
            risk_factors={"contributing": [], "unavailable": []},
            explanation="Low risk score.",
            guidance=["Monitor symptoms."],
            prediction_status="unavailable",
            prediction_summary={"error": "Prediction unavailable"},
            assessment_status="complete",
            methodology_version="proto-0.1.0",
            input_fingerprint="fp-102",
        )

        self.db.add_all([self.ra_complete, self.ra_partial])
        self.db.commit()
        ensure_seeded(self.db)

        # Generate Module 5 recommendations for ra_complete only
        generate_recommendations(self.db, user_id=1, risk_assessment_id="ra-complete-101")

        def override_get_db():
            try:
                yield self.db
            finally:
                pass

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        self.h_u1 = {"Authorization": f"Bearer {create_access_token(1, 'patient')}"}
        self.h_u2 = {"Authorization": f"Bearer {create_access_token(2, 'patient')}"}
        self.h_doc = {"Authorization": f"Bearer {create_access_token(3, 'doctor')}"}

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def test_generate_complete_report_and_prevent_duplicates(self):
        res1 = self.client.post("/api/health-reports/generate", json={"risk_assessment_id": "ra-complete-101"}, headers=self.h_u1)
        self.assertEqual(res1.status_code, 201)
        data = res1.json()

        self.assertEqual(data["patient_info"]["full_name"], "Rahul")
        self.assertEqual(data["symptom_analysis"]["selected_symptoms"], ["fever", "headache", "body_pain"])
        self.assertEqual(data["disease_prediction"]["prediction_status"], "available")
        self.assertEqual(data["disease_prediction"]["predictions"][0]["score_label"], "SVM decision score")
        self.assertEqual(data["risk_assessment"]["risk_category"], "MODERATE")
        self.assertTrue(data["treatment_recommendations"]["available"])
        self.assertTrue(len(data["treatment_recommendations"]["healthcare_recommendations"]) > 0)
        self.assertIn("not a medical diagnosis", data["disclaimer"].lower())

        # Repeated generation returns 200 OK with the exact same report_id
        res2 = self.client.post("/api/health-reports/generate", json={"risk_assessment_id": "ra-complete-101"}, headers=self.h_u1)
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.json()["report_id"], data["report_id"])

    def test_handles_missing_prediction_and_missing_recommendations_safely(self):
        res = self.client.post("/api/health-reports/generate", json={"symptom_assessment_id": "102"}, headers=self.h_u1)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["disease_prediction"]["prediction_status"], "unavailable")
        self.assertEqual(data["disease_prediction"]["predictions"], [])
        self.assertFalse(data["treatment_recommendations"]["available"])
        self.assertIsNotNone(data["treatment_recommendations"]["unavailable_reason"])

    def test_history_detail_summary_and_pdf_download(self):
        gen = self.client.post("/api/health-reports/generate", json={"risk_assessment_id": "ra-complete-101"}, headers=self.h_u1)
        report_id = gen.json()["report_id"]

        hist = self.client.get("/api/health-reports", headers=self.h_u1)
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(hist.json()["total"], 1)

        detail = self.client.get(f"/api/health-reports/{report_id}", headers=self.h_u1)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["report_id"], report_id)

        summary = self.client.get("/api/health-reports/summary", headers=self.h_u1)
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.json()["total_health_reports"], 1)

        pdf_res = self.client.get(f"/api/health-reports/{report_id}/download", headers=self.h_u1)
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.headers["content-type"], "application/pdf")
        self.assertTrue(pdf_res.content.startswith(b"%PDF-"))

    def test_snapshot_preservation_when_later_data_changes(self):
        gen = self.client.post("/api/health-reports/generate", json={"risk_assessment_id": "ra-complete-101"}, headers=self.h_u1)
        report_id = gen.json()["report_id"]

        # Add a newer medical record after the report was created
        self.db.add(MedicalRecord(patient_id=1, record_type="condition", title="New Condition", status="active"))
        self.db.commit()

        fetched = self.client.get(f"/api/health-reports/{report_id}", headers=self.h_u1).json()
        titles = [h["title"] for h in fetched["patient_info"]["active_medical_history"]]
        self.assertEqual(titles, ["Mild Asthma"])

    def test_access_control_and_validation(self):
        gen = self.client.post("/api/health-reports/generate", json={"risk_assessment_id": "ra-complete-101"}, headers=self.h_u1)
        report_id = gen.json()["report_id"]

        # Another patient cannot view or download
        self.assertEqual(self.client.get(f"/api/health-reports/{report_id}", headers=self.h_u2).status_code, 404)
        self.assertEqual(self.client.get(f"/api/health-reports/{report_id}/download", headers=self.h_u2).status_code, 404)

        # Unauthenticated request rejected
        self.assertEqual(self.client.get("/api/health-reports").status_code, 401)

        # Non-patient role rejected
        self.assertEqual(self.client.get("/api/health-reports", headers=self.h_doc).status_code, 403)

        # Invalid assessment reference returns 404
        bad = self.client.post("/api/health-reports/generate", json={"risk_assessment_id": "nonexistent-id"}, headers=self.h_u1)
        self.assertEqual(bad.status_code, 404)


if __name__ == "__main__":
    unittest.main()