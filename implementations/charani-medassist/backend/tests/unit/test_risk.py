"""Tests: risk assessment, scoring, emergency flags, recommendations."""
import pytest
import json

BASIC_RISK_PAYLOAD = {
    "symptoms": ["fever", "fatigue", "headache"],
    "age": 35,
    "has_diabetes": False,
    "has_hypertension": False,
    "has_heart_disease": False,
    "is_smoker": False,
}

EMERGENCY_PAYLOAD = {
    "symptoms": ["chest_pain", "shortness_of_breath", "palpitations"],
    "age": 60,
    "has_heart_disease": True,
    "has_hypertension": True,
}


def test_create_risk_assessment(client, auth_headers):
    resp = client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "risk_score" in data
    assert "severity" in data
    assert data["severity"] in ("low", "moderate", "high", "critical")
    assert data["is_emergency"] is False


def test_emergency_flag(client, auth_headers):
    resp = client.post("/api/v1/risk/assess", json=EMERGENCY_PAYLOAD, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["is_emergency"] is True
    assert data["emergency_message"] is not None
    assert data["severity"] in ("high", "critical")


def test_risk_score_increases_with_comorbidities(client, auth_headers):
    base_resp = client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers).json()
    high_risk_payload = {**BASIC_RISK_PAYLOAD, "has_diabetes": True, "has_hypertension": True, "has_heart_disease": True, "age": 70}
    high_resp = client.post("/api/v1/risk/assess", json=high_risk_payload, headers=auth_headers).json()
    assert high_resp["risk_score"] > base_resp["risk_score"]


def test_list_risk_assessments(client, auth_headers):
    client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers)
    resp = client.get("/api/v1/risk/assessments", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


def test_get_single_assessment(client, auth_headers):
    created = client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers).json()
    resp = client.get(f"/api/v1/risk/assessments/{created['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


def test_get_missing_assessment(client, auth_headers):
    resp = client.get("/api/v1/risk/assessments/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_recommendation_generated(client, auth_headers):
    created = client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers).json()
    resp = client.get(f"/api/v1/risk/recommendations/{created['id']}", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    recs = json.loads(data["recommendations"])
    assert isinstance(recs, list)
    assert len(recs) >= 1
    assert data["disclaimer"] is not None


def test_list_recommendations(client, auth_headers):
    client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers)
    resp = client.get("/api/v1/risk/recommendations", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_risk_unauthenticated(client):
    resp = client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD)
    assert resp.status_code == 401


def test_explanations_present(client, auth_headers):
    resp = client.post("/api/v1/risk/assess", json=BASIC_RISK_PAYLOAD, headers=auth_headers).json()
    explanations = json.loads(resp["explanations"])
    assert isinstance(explanations, list)
    assert len(explanations) > 0
