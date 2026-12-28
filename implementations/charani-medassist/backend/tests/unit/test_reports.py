"""Tests: health report generation and PDF download."""
import pytest


def test_generate_report(client, auth_headers):
    resp = client.post("/api/v1/reports/generate", headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert "title" in data
    assert "summary" in data


def test_list_reports(client, auth_headers):
    client.post("/api/v1/reports/generate", headers=auth_headers)
    resp = client.get("/api/v1/reports/", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


def test_get_single_report(client, auth_headers):
    created = client.post("/api/v1/reports/generate", headers=auth_headers).json()
    resp = client.get(f"/api/v1/reports/{created['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


def test_download_pdf(client, auth_headers):
    created = client.post("/api/v1/reports/generate", headers=auth_headers).json()
    resp = client.get(f"/api/v1/reports/{created['id']}/download", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert len(resp.content) > 100  # Non-empty PDF


def test_get_missing_report(client, auth_headers):
    resp = client.get("/api/v1/reports/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_report_unauthenticated(client):
    resp = client.post("/api/v1/reports/generate")
    assert resp.status_code == 401
