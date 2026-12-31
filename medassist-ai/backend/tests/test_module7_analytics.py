import os
import unittest
from datetime import datetime, timedelta, timezone

os.environ.setdefault("DATABASE_URL", "sqlite://")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import database
from app.database import Base, get_db
from app.main import app
from app.models import AccessGrant, SymptomAssessment, User
from app.security import create_access_token
from health_reports.models import HealthReport
from risk_assessment.models import RiskAssessment


class Module7AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.eng = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.eng)
        self._orig_session_local = database.SessionLocal
        database.SessionLocal = sessionmaker(bind=self.eng, autoflush=False, autocommit=False)
        self.db = Session(self.eng)

        now = datetime.now(timezone.utc)
        old_dt = now - timedelta(days=60)

        self.p1 = User(
            id=1, full_name="Rahul", email="rahul@test.com", hashed_password="x", age=28, gender="male", role="patient"
        )
        self.p2 = User(
            id=2, full_name="Priya", email="priya@test.com", hashed_password="x", age=30, gender="female", role="patient"
        )
        self.p3 = User(
            id=3, full_name="Empty Patient", email="empty@test.com", hashed_password="x", age=22, gender="other", role="patient"
        )
        self.doctor = User(
            id=4, full_name="Dr. Rao", email="rao@test.com", hashed_password="x", age=45, gender="male", role="doctor"
        )
        self.admin = User(
            id=5, full_name="Admin", email="admin@test.com", hashed_password="x", age=35, gender="other", role="admin"
        )
        self.db.add_all([self.p1, self.p2, self.p3, self.doctor, self.admin])
        self.db.add(AccessGrant(patient_id=1, grantee_id=4))

        self.db.add_all([
            SymptomAssessment(id=101, user_id=1, selected_symptoms=["fever", "headache"], created_at=now - timedelta(days=2)),
            SymptomAssessment(id=102, user_id=1, selected_symptoms=["fever", "cough"], created_at=old_dt),
            SymptomAssessment(id=103, user_id=2, selected_symptoms=["fatigue", "headache"], created_at=now - timedelta(days=1)),
        ])

        self.db.add_all([
            RiskAssessment(
                assessment_id="ra-1",
                user_id=1,
                symptom_assessment_id="101",
                severity_level="MODERATE",
                risk_score=48,
                risk_category="MODERATE",
                emergency_flag=False,
                emergency_reasons=[],
                risk_factors={"contributing": [], "unavailable": []},
                explanation="Moderate",
                guidance=[],
                prediction_status="available",
                prediction_summary={
                    "score_type": "svm_decision_function",
                    "top": [{"disease": "Dengue", "score": 0.65}],
                },
                assessment_status="complete",
                methodology_version="v1",
                input_fingerprint="fp-1",
                created_at=now - timedelta(days=2),
            ),
            RiskAssessment(
                assessment_id="ra-2",
                user_id=2,
                symptom_assessment_id="103",
                severity_level="SEVERE",
                risk_score=82,
                risk_category="HIGH",
                emergency_flag=True,
                emergency_reasons=["Chest pain"],
                risk_factors={"contributing": [], "unavailable": []},
                explanation="High risk",
                guidance=[],
                prediction_status="available",
                prediction_summary={
                    "score_type": "svm_decision_function",
                    "top": [{"disease": "Malaria", "score": 1.15}],
                },
                assessment_status="complete",
                methodology_version="v1",
                input_fingerprint="fp-2",
                created_at=now - timedelta(days=1),
            ),
        ])

        self.db.add(
            HealthReport(
                report_id="hr-1",
                user_id=1,
                symptom_assessment_id="101",
                risk_assessment_id="ra-1",
                report_snapshot={"ok": True},
                created_at=now - timedelta(days=2),
            )
        )
        self.db.commit()

        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)

        self.h_p1 = {"Authorization": f"Bearer {create_access_token('1', 'patient')}"}
        self.h_p3 = {"Authorization": f"Bearer {create_access_token('3', 'patient')}"}
        self.h_doc = {"Authorization": f"Bearer {create_access_token('4', 'doctor')}"}
        self.h_admin = {"Authorization": f"Bearer {create_access_token('5', 'admin')}"}

    def tearDown(self):
        app.dependency_overrides.clear()
        database.SessionLocal = self._orig_session_local
        self.db.close()
        self.eng.dispose()

    def test_requires_auth(self):
        r = self.client.get("/api/analytics/summary")
        self.assertEqual(r.status_code, 401)

    def test_admin_global_summary_and_date_filters(self):
        r_all = self.client.get("/api/analytics/summary?period=all", headers=self.h_admin)
        self.assertEqual(r_all.status_code, 200)
        d = r_all.json()
        self.assertEqual(d["scope"], "global")
        self.assertEqual(d["total_users"], 5)
        self.assertEqual(d["total_symptom_assessments"], 3)
        self.assertEqual(d["total_disease_predictions"], 2)
        self.assertEqual(d["total_risk_assessments"], 2)
        self.assertEqual(d["total_health_reports"], 1)

        # 30d excludes the 60-day-old symptom assessment
        r_30 = self.client.get("/api/analytics/summary?period=30d", headers=self.h_admin)
        self.assertEqual(r_30.status_code, 200)
        self.assertEqual(r_30.json()["total_symptom_assessments"], 2)

    def test_doctor_and_patient_rbac_scoping(self):
        # Doctor only has AccessGrant for patient 1 (not patient 2)
        r_doc = self.client.get("/api/analytics/summary?period=all", headers=self.h_doc)
        self.assertEqual(r_doc.status_code, 200)
        doc_data = r_doc.json()
        self.assertEqual(doc_data["scope"], "authorized_patients")
        self.assertIsNone(doc_data["total_users"])
        self.assertEqual(doc_data["authorized_patients"], 1)
        self.assertEqual(doc_data["total_symptom_assessments"], 2)
        self.assertEqual(doc_data["total_disease_predictions"], 1)

        # Patient 1 only sees their own 2 symptom assessments and 1 prediction
        r_p1 = self.client.get("/api/analytics/summary?period=all", headers=self.h_p1)
        self.assertEqual(r_p1.status_code, 200)
        self.assertEqual(r_p1.json()["scope"], "personal")
        self.assertEqual(r_p1.json()["total_symptom_assessments"], 2)
        self.assertEqual(r_p1.json()["total_disease_predictions"], 1)

    def test_disease_distribution_and_symptom_trends(self):
        r_dis = self.client.get("/api/analytics/disease-distribution?period=all", headers=self.h_admin)
        self.assertEqual(r_dis.status_code, 200)
        dis = r_dis.json()
        self.assertEqual(dis["total_predictions"], 2)
        diseases = {item["disease"]: item["count"] for item in dis["items"]}
        self.assertEqual(diseases, {"Dengue": 1, "Malaria": 1})

        r_sym = self.client.get("/api/analytics/symptom-trends?period=all&granularity=month", headers=self.h_admin)
        self.assertEqual(r_sym.status_code, 200)
        sym = r_sym.json()
        self.assertEqual(sym["total_assessments"], 3)
        self.assertGreaterEqual(len(sym["time_series"]), 2)
        self.assertTrue(len(sym["top_combinations"]) >= 1)

    def test_healthcare_insights_and_empty_state(self):
        r_ins = self.client.get("/api/analytics/healthcare-insights?period=all", headers=self.h_admin)
        self.assertEqual(r_ins.status_code, 200)
        ins = r_ins.json()
        self.assertEqual(ins["total_risk_assessments"], 2)
        self.assertEqual(ins["emergency_count"], 1)
        self.assertEqual(ins["emergency_rate_pct"], 50.0)

        # Patient 3 has no records
        r_empty = self.client.get("/api/analytics/disease-distribution?period=all", headers=self.h_p3)
        self.assertEqual(r_empty.status_code, 200)
        self.assertEqual(r_empty.json()["total_predictions"], 0)
        self.assertEqual(r_empty.json()["items"], [])

    def test_system_performance_admin_only_and_middleware_logging(self):
        # Non-admins are blocked
        self.assertEqual(self.client.get("/api/analytics/system-performance", headers=self.h_p1).status_code, 403)
        self.assertEqual(self.client.get("/api/analytics/system-performance", headers=self.h_doc).status_code, 403)

        # Trigger a couple of API requests so middleware logs them
        self.client.get("/api/analytics/summary?period=all", headers=self.h_admin)
        r_perf = self.client.get("/api/analytics/system-performance?period=all", headers=self.h_admin)
        self.assertEqual(r_perf.status_code, 200)
        perf = r_perf.json()
        self.assertGreaterEqual(perf["total_requests"], 1)
        self.assertGreaterEqual(perf["avg_response_ms"], 0.0)
        self.assertTrue(len(perf["slowest_endpoints"]) >= 1)


if __name__ == "__main__":
    unittest.main()
