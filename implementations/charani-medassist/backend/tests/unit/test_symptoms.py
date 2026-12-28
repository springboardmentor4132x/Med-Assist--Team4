"""Tests: symptom catalogue and assessments."""
import pytest


def test_list_symptoms(client):
    resp = client.get("/api/v1/symptoms/")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 10
    assert all("name" in s for s in data)


def test_search_symptoms(client):
    resp = client.get("/api/v1/symptoms/?search=fever")
    assert resp.status_code == 200
    data = resp.json()
    assert any("fever" in s["name"] for s in data)


def test_symptom_correlations(client):
    resp = client.get("/api/v1/symptoms/correlations/fever")
    assert resp.status_code == 200
    data = resp.json()
    assert "related_symptoms" in data
    assert "chills" in data["related_symptoms"]


def test_symptom_correlations_unknown(client):
    resp = client.get("/api/v1/symptoms/correlations/unknownsymptom")
    assert resp.status_code == 200
    assert resp.json()["related_symptoms"] == []


def test_submit_assessment(client, auth_headers):
    resp = client.post("/api/v1/symptoms/assessments", json={
        "symptom_names": ["fever", "cough", "fatigue"],
        "assessment_notes": "Feeling unwell for 2 days",
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "fever" in data["symptoms_reported"]


def test_list_assessments(client, auth_headers):
    client.post("/api/v1/symptoms/assessments", json={"symptom_names": ["headache"]}, headers=auth_headers)
    resp = client.get("/api/v1/symptoms/assessments", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_submit_assessment_unauthenticated(client):
    resp = client.post("/api/v1/symptoms/assessments", json={"symptom_names": ["fever"]})
    assert resp.status_code == 401
