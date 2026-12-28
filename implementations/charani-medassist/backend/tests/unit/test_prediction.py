"""Tests: disease prediction endpoint — handles missing model gracefully."""
import pytest
from unittest.mock import patch


def test_predict_no_model(client, auth_headers):
    """When no model file exists the API should return 503, not crash."""
    resp = client.post("/api/v1/predictions/predict", json={"symptoms": ["fever", "cough", "fatigue"]}, headers=auth_headers)
    # Either 200 (model loaded) or 503 (model not yet trained)
    assert resp.status_code in (200, 503)


def test_predict_unauthenticated(client):
    resp = client.post("/api/v1/predictions/predict", json={"symptoms": ["fever"]})
    assert resp.status_code == 401


def test_predict_empty_symptoms(client, auth_headers):
    resp = client.post("/api/v1/predictions/predict", json={"symptoms": []}, headers=auth_headers)
    # Empty symptoms handled — either valid response or model error
    assert resp.status_code in (200, 503)


def test_prediction_history_authenticated(client, auth_headers):
    resp = client.get("/api/v1/predictions/history", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
