"""
Integration test: full patient workflow from registration to report.
Register → Login → Add medical record → Submit symptoms → Risk assess → Generate report
"""
import pytest
import json


def test_full_patient_workflow(client):
    # 1. Register
    reg = client.post("/api/v1/auth/register", json={
        "email": "workflow_patient@example.com",
        "full_name": "Workflow Patient",
        "password": "WorkPass123",
        "role": "patient",
    })
    assert reg.status_code == 201

    # 2. Login
    login = client.post("/api/v1/auth/login", json={
        "email": "workflow_patient@example.com",
        "password": "WorkPass123",
    })
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Update profile
    profile = client.put("/api/v1/users/me", json={"phone": "+9876543210", "gender": "Female", "date_of_birth": "1990-05-15"}, headers=headers)
    assert profile.status_code == 200

    # 4. Add medical record
    record = client.post("/api/v1/medical/records", json={
        "diagnosis": "Hypertension Stage 1",
        "medications": "Amlodipine 5mg",
        "visit_date": "2026-11-01",
        "doctor_name": "Dr. Adams",
    }, headers=headers)
    assert record.status_code == 201
    assert record.json()["diagnosis"] == "Hypertension Stage 1"

    # 5. Submit symptom assessment
    assessment = client.post("/api/v1/symptoms/assessments", json={
        "symptom_names": ["headache", "dizziness", "palpitations"],
        "assessment_notes": "Recurring for 3 days",
    }, headers=headers)
    assert assessment.status_code == 201

    # 6. Create risk assessment
    risk = client.post("/api/v1/risk/assess", json={
        "symptoms": ["headache", "dizziness", "palpitations"],
        "age": 36,
        "has_hypertension": True,
    }, headers=headers)
    assert risk.status_code == 201
    risk_data = risk.json()
    assert risk_data["risk_score"] > 0
    assert "explanations" in risk_data

    # 7. Get recommendation
    rec = client.get(f"/api/v1/risk/recommendations/{risk_data['id']}", headers=headers)
    assert rec.status_code == 200
    recs_list = json.loads(rec.json()["recommendations"])
    assert len(recs_list) >= 1

    # 8. Generate and download report
    report = client.post("/api/v1/reports/generate", headers=headers)
    assert report.status_code == 201
    report_id = report.json()["id"]

    pdf = client.get(f"/api/v1/reports/{report_id}/download", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    # PDF starts with %PDF
    assert pdf.content[:4] == b"%PDF"


def test_doctor_patient_access_workflow(client):
    # Register patient and doctor
    client.post("/api/v1/auth/register", json={"email": "integ_patient@example.com", "full_name": "Integ Patient", "password": "Pass1234", "role": "patient"})
    client.post("/api/v1/auth/register", json={"email": "integ_doctor@example.com", "full_name": "Integ Doctor", "password": "Pass1234", "role": "doctor"})

    patient_login = client.post("/api/v1/auth/login", json={"email": "integ_patient@example.com", "password": "Pass1234"})
    patient_headers = {"Authorization": f"Bearer {patient_login.json()['access_token']}"}
    patient_id = patient_login.json()["user"]["id"]

    doctor_login = client.post("/api/v1/auth/login", json={"email": "integ_doctor@example.com", "password": "Pass1234"})
    doctor_headers = {"Authorization": f"Bearer {doctor_login.json()['access_token']}"}
    doctor_id = doctor_login.json()["user"]["id"]

    # Doctor should not access patient records without permission
    denied = client.get(f"/api/v1/medical/patients/{patient_id}/records", headers=doctor_headers)
    assert denied.status_code == 403

    # Patient grants access
    grant = client.post("/api/v1/medical/access/grant", json={"doctor_id": doctor_id}, headers=patient_headers)
    assert grant.status_code == 201

    # Doctor can now access
    allowed = client.get(f"/api/v1/medical/patients/{patient_id}/records", headers=doctor_headers)
    assert allowed.status_code == 200

    # Revoke and verify
    client.delete(f"/api/v1/medical/access/revoke/{doctor_id}", headers=patient_headers)
    revoked = client.get(f"/api/v1/medical/patients/{patient_id}/records", headers=doctor_headers)
    assert revoked.status_code == 403
