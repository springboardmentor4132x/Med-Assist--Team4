"""Tests: analytics endpoints — admin only."""
import pytest


def test_analytics_summary_admin(client, admin_headers):
    resp = client.get("/api/v1/analytics/summary", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_users" in data
    assert "total_assessments" in data


def test_analytics_disease_distribution(client, admin_headers):
    resp = client.get("/api/v1/analytics/disease-distribution", headers=admin_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_analytics_symptom_trends(client, admin_headers):
    resp = client.get("/api/v1/analytics/symptom-trends", headers=admin_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_analytics_risk_distribution(client, admin_headers):
    resp = client.get("/api/v1/analytics/risk-distribution", headers=admin_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_analytics_forbidden_for_patient(client, auth_headers):
    resp = client.get("/api/v1/analytics/summary", headers=auth_headers)
    assert resp.status_code == 403


def test_analytics_unauthenticated(client):
    resp = client.get("/api/v1/analytics/summary")
    assert resp.status_code == 401
