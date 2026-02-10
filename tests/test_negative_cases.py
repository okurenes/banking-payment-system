"""
Test Suite: Negative paths, authorization & business-rule edge cases
Author: Senior Test Engineer (revision round 1)

Added after review of v1 (happy-path only). Each test targets a specific
risk identified during review: invalid input, missing/insufficient
authorization, and core banking business-rule violations.
"""
from decimal import Decimal

from app import models
from tests.conftest import login_user, register_user


# ---------------------------------------------------------------------------
# Auth - negative cases
# ---------------------------------------------------------------------------
def test_register_duplicate_username_returns_409(client):
    register_user(client, username="alice")
    response = register_user(client, username="alice", email="other@example.com")
    assert response.status_code == 409


def test_login_with_wrong_password_returns_401(client):
    register_user(client, username="alice", password="StrongPass123")
    response = login_user(client, username="alice", password="WrongPassword")
    assert response.status_code == 401


def test_protected_endpoint_without_token_returns_401(client):
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_protected_endpoint_with_invalid_token_returns_401(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Input validation - deposit/withdraw amount
# ---------------------------------------------------------------------------
def test_deposit_with_negative_amount_returns_422(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/deposit",
        json={"amount": "-50.00"},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_deposit_with_zero_amount_returns_422(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/deposit",
        json={"amount": "0"},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_deposit_with_more_than_two_decimals_returns_422(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/deposit",
        json={"amount": "10.999"},
        headers=auth_headers,
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Withdraw - business rule violations
# ---------------------------------------------------------------------------
def test_withdraw_more_than_balance_returns_400(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/withdraw",
        json={"amount": "1000.01"},
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "insufficient" in response.json()["detail"].lower()


def test_withdraw_from_nonexistent_account_returns_404(client, auth_headers):
    response = client.post(
        "/accounts/TR0000000000/withdraw",
        json={"amount": "10.00"},
        headers=auth_headers,
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Authorization - cross-user account access
# ---------------------------------------------------------------------------
def test_user_cannot_access_another_users_account(client, funded_account, auth_headers):
    # second user "bob" tries to read alice's account
    register_user(client, username="bob", email="bob@example.com")
    bob_login = login_user(client, username="bob")
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    response = client.get(
        f"/accounts/{funded_account['account_number']}", headers=bob_headers
    )
    assert response.status_code == 403


def test_user_cannot_withdraw_from_another_users_account(client, funded_account, auth_headers):
    register_user(client, username="bob", email="bob@example.com")
    bob_login = login_user(client, username="bob")
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    response = client.post(
        f"/accounts/{funded_account['account_number']}/withdraw",
        json={"amount": "10.00"},
        headers=bob_headers,
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Transfers - business rule violations
# ---------------------------------------------------------------------------
def test_transfer_to_same_account_returns_400(client, funded_account, auth_headers):
    response = client.post(
        "/transfers",
        json={
            "from_account_number": funded_account["account_number"],
            "to_account_number": funded_account["account_number"],
            "amount": "10.00",
        },
        headers=auth_headers,
    )
    # Caught either by the schema validator or the service-layer check
    assert response.status_code in (400, 422)


def test_transfer_with_currency_mismatch_returns_400(client, funded_account, auth_headers):
    usd_resp = client.post(
        "/accounts",
        json={"account_type": "savings", "currency": "USD"},
        headers=auth_headers,
    )
    usd_account = usd_resp.json()

    response = client.post(
        "/transfers",
        json={
            "from_account_number": funded_account["account_number"],  # TRY
            "to_account_number": usd_account["account_number"],  # USD
            "amount": "100.00",
        },
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "currency" in response.json()["detail"].lower()


def test_transfer_exceeding_daily_limit_returns_400(client, auth_headers):
    # Fund an account well above the daily transfer limit (10,000.00)
    acc_resp = client.post(
        "/accounts", json={"account_type": "checking", "currency": "TRY"}, headers=auth_headers
    )
    source = acc_resp.json()
    client.post(
        f"/accounts/{source['account_number']}/deposit",
        json={"amount": "20000.00"},
        headers=auth_headers,
    )

    dest_resp = client.post(
        "/accounts", json={"account_type": "checking", "currency": "TRY"}, headers=auth_headers
    )
    dest = dest_resp.json()

    response = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "10000.01",
        },
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "daily" in response.json()["detail"].lower()


def test_transfer_to_nonexistent_destination_returns_404(client, funded_account, auth_headers):
    response = client.post(
        "/transfers",
        json={
            "from_account_number": funded_account["account_number"],
            "to_account_number": "TR9999999999",
            "amount": "10.00",
        },
        headers=auth_headers,
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Account status - frozen accounts (white-box: status set directly in DB)
# ---------------------------------------------------------------------------
def test_deposit_to_frozen_account_returns_400(client, funded_account, auth_headers, db_session):
    account = (
        db_session.query(models.Account)
        .filter(models.Account.account_number == funded_account["account_number"])
        .first()
    )
    account.status = models.AccountStatus.frozen
    db_session.commit()

    response = client.post(
        f"/accounts/{funded_account['account_number']}/deposit",
        json={"amount": "10.00"},
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "frozen" in response.json()["detail"].lower()


def test_withdraw_from_frozen_account_returns_400(client, funded_account, auth_headers, db_session):
    account = (
        db_session.query(models.Account)
        .filter(models.Account.account_number == funded_account["account_number"])
        .first()
    )
    account.status = models.AccountStatus.frozen
    db_session.commit()

    response = client.post(
        f"/accounts/{funded_account['account_number']}/withdraw",
        json={"amount": "10.00"},
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "frozen" in response.json()["detail"].lower()
