"""Tests: medical records CRUD and access control."""
import pytest


RECORD_PAYLOAD = {
    "diagnosis": "Seasonal flu",
    "medications": "Paracetamol 500mg",
    "allergies": "Penicillin",
    "notes": "Patient advised to rest and hydrate.",
    "visit_date": "2026-12-01",
    "doctor_name": "Dr. Smith",
    "record_type": "general",
}


def test_create_record(client, auth_headers):
    resp = client.post("/api/v1/medical/records", json=RECORD_PAYLOAD, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["diagnosis"] == "Seasonal flu"
    assert data["id"] is not None


def test_list_records(client, auth_headers):
    client.post("/api/v1/medical/records", json=RECORD_PAYLOAD, headers=auth_headers)
    resp = client.get("/api/v1/medical/records", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


def test_get_single_record(client, auth_headers):
    created = client.post("/api/v1/medical/records", json=RECORD_PAYLOAD, headers=auth_headers).json()
    resp = client.get(f"/api/v1/medical/records/{created['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


def test_update_record(client, auth_headers):
    created = client.post("/api/v1/medical/records", json=RECORD_PAYLOAD, headers=auth_headers).json()
    resp = client.put(f"/api/v1/medical/records/{created['id']}", json={"diagnosis": "Updated diagnosis"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["diagnosis"] == "Updated diagnosis"


def test_delete_record(client, auth_headers):
    created = client.post("/api/v1/medical/records", json=RECORD_PAYLOAD, headers=auth_headers).json()
    del_resp = client.delete(f"/api/v1/medical/records/{created['id']}", headers=auth_headers)
    assert del_resp.status_code == 204
    get_resp = client.get(f"/api/v1/medical/records/{created['id']}", headers=auth_headers)
    assert get_resp.status_code == 404


def test_get_missing_record(client, auth_headers):
    resp = client.get("/api/v1/medical/records/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_access_control_unauthenticated(client):
    resp = client.get("/api/v1/medical/records")
    assert resp.status_code == 401


def test_grant_revoke_access(client):
    # Register patient and doctor
    client.post("/api/v1/auth/register", json={"email": "patientA@example.com", "full_name": "Pat A", "password": "Pass1234", "role": "patient"})
    client.post("/api/v1/auth/register", json={"email": "doctorA@example.com", "full_name": "Doc A", "password": "Pass1234", "role": "doctor"})

    patient_resp = client.post("/api/v1/auth/login", json={"email": "patientA@example.com", "password": "Pass1234"})
    patient_token = patient_resp.json()["access_token"]
    patient_headers = {"Authorization": f"Bearer {patient_token}"}

    doctor_resp = client.post("/api/v1/auth/login", json={"email": "doctorA@example.com", "password": "Pass1234"})
    doctor_id = doctor_resp.json()["user"]["id"]

    # Grant access
    grant_resp = client.post("/api/v1/medical/access/grant", json={"doctor_id": doctor_id}, headers=patient_headers)
    assert grant_resp.status_code == 201

    # List access
    list_resp = client.get("/api/v1/medical/access/list", headers=patient_headers)
    assert list_resp.status_code == 200
    assert any(p["doctor_id"] == doctor_id for p in list_resp.json())

    # Revoke access
    revoke_resp = client.delete(f"/api/v1/medical/access/revoke/{doctor_id}", headers=patient_headers)
    assert revoke_resp.status_code == 204
