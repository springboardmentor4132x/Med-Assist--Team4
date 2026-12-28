"""
Test configuration — uses a file-based SQLite database that is
recreated fresh before every test function.
"""
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.base import Base, get_db
from app.main import app
from app.services.symptom_service import seed_symptoms

DB_FILE = "./test_medassist.db"
TEST_DB_URL = f"sqlite:///{DB_FILE}"


def make_engine():
    return create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})


@pytest.fixture
def db_engine():
    # Always start with a clean database
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    eng = make_engine()
    Base.metadata.create_all(bind=eng)
    yield eng
    eng.dispose()
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)


@pytest.fixture
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine)
    db = Session()
    seed_symptoms(db)
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def registered_user(client):
    resp = client.post("/api/v1/auth/register", json={
        "email": "testpatient@example.com",
        "full_name": "Test Patient",
        "password": "TestPass1",
        "role": "patient",
    })
    assert resp.status_code == 201, f"Register failed: {resp.text}"
    return resp.json()


@pytest.fixture
def auth_headers(client, registered_user):
    resp = client.post("/api/v1/auth/login", json={
        "email": "testpatient@example.com",
        "password": "TestPass1",
    })
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client):
    client.post("/api/v1/auth/register", json={
        "email": "admin_test@example.com",
        "full_name": "Admin User",
        "password": "AdminPass1",
        "role": "admin",
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": "admin_test@example.com",
        "password": "AdminPass1",
    })
    assert resp.status_code == 200, f"Admin login failed: {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
