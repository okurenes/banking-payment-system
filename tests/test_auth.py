"""
Test Suite: Authentication
Author: Test Engineer (v1 - initial happy-path coverage)
"""


def test_register_new_user_returns_201(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "full_name": "Alice Tester",
            "password": "StrongPass123",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert "hashed_password" not in body


def test_login_with_correct_credentials_returns_token(client):
    client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "full_name": "Alice Tester",
            "password": "StrongPass123",
        },
    )

    response = client.post(
        "/auth/login",
        data={"username": "alice", "password": "StrongPass123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


def test_get_me_with_valid_token(client, auth_headers):
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["username"] == "alice"
