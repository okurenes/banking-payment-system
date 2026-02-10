from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    """Provide a fresh, isolated in-memory SQLite database for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    """A TestClient whose `get_db` dependency points at the isolated test DB."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_user(client, username="alice", password="StrongPass123", email=None):
    email = email or f"{username}@example.com"
    response = client.post(
        "/auth/register",
        json={
            "username": username,
            "email": email,
            "full_name": username.title(),
            "password": password,
        },
    )
    return response


def login_user(client, username="alice", password="StrongPass123"):
    response = client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )
    return response


@pytest.fixture()
def auth_headers(client):
    """Register + log in a default user, return Authorization headers."""
    register_user(client)
    login_resp = login_user(client)
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def funded_account(client, auth_headers):
    """Create an account for the default user and deposit 1000.00 into it."""
    create_resp = client.post(
        "/accounts",
        json={"account_type": "checking", "currency": "TRY"},
        headers=auth_headers,
    )
    account = create_resp.json()
    client.post(
        f"/accounts/{account['account_number']}/deposit",
        json={"amount": "1000.00", "description": "initial funding"},
        headers=auth_headers,
    )
    return account


@pytest.fixture()
def empty_account(client, auth_headers):
    """Create a fresh account for the default user with a 0.00 balance."""
    create_resp = client.post(
        "/accounts",
        json={"account_type": "checking", "currency": "TRY"},
        headers=auth_headers,
    )
    return create_resp.json()
