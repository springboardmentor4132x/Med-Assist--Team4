"""Tests: user profile update and admin operations."""
import pytest


def test_update_profile(client, auth_headers):
    resp = client.put("/api/v1/users/me", json={
        "phone": "+1234567890",
        "gender": "Male",
        "address": "123 Test Street",
    }, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["phone"] == "+1234567890"
    assert data["gender"] == "Male"


def test_list_users_as_admin(client, admin_headers):
    resp = client.get("/api/v1/users/", headers=admin_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_users_as_patient_forbidden(client, auth_headers):
    resp = client.get("/api/v1/users/", headers=auth_headers)
    assert resp.status_code == 403


def test_admin_stats(client, admin_headers):
    resp = client.get("/api/v1/users/admin/stats", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_users" in data
    assert "by_role" in data


def test_change_role(client, admin_headers, registered_user):
    user_id = registered_user["id"]
    resp = client.put(f"/api/v1/users/{user_id}/role", json={"role": "doctor"}, headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["role"] == "doctor"


def test_change_status(client, admin_headers, registered_user):
    user_id = registered_user["id"]
    resp = client.put(f"/api/v1/users/{user_id}/status", json={"is_active": False}, headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False
