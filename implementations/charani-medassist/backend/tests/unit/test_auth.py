"""Tests: registration, login, JWT, profile."""
import pytest


def test_register_success(client):
    resp = client.post("/api/v1/auth/register", json={
        "email": "new_user@example.com",
        "full_name": "New User",
        "password": "Password123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new_user@example.com"
    assert data["role"] == "patient"
    assert "hashed_password" not in data


def test_register_duplicate_email(client, registered_user):
    resp = client.post("/api/v1/auth/register", json={
        "email": "testpatient@example.com",
        "full_name": "Duplicate",
        "password": "Password123",
    })
    assert resp.status_code == 400


def test_register_short_password(client):
    resp = client.post("/api/v1/auth/register", json={
        "email": "weak@example.com",
        "full_name": "Weak Password",
        "password": "123",
    })
    assert resp.status_code == 422


def test_login_success(client, registered_user):
    resp = client.post("/api/v1/auth/login", json={
        "email": "testpatient@example.com",
        "password": "TestPass1",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "testpatient@example.com"


def test_login_wrong_password(client, registered_user):
    resp = client.post("/api/v1/auth/login", json={
        "email": "testpatient@example.com",
        "password": "WrongPass999",
    })
    assert resp.status_code == 401


def test_login_nonexistent_user(client):
    resp = client.post("/api/v1/auth/login", json={
        "email": "ghost@example.com",
        "password": "Whatever123",
    })
    assert resp.status_code == 401


def test_get_me_authenticated(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "testpatient@example.com"


def test_get_me_unauthenticated(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_get_me_invalid_token(client):
    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert resp.status_code == 401
