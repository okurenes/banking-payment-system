"""
Test Suite: Equivalence Partitioning (EP)
Author: QA Lead (revision round 2)

Each input below is divided into valid and invalid equivalence classes.
Only one representative value per class is tested, per ISTQB EP technique.
"""
import pytest

from tests.conftest import register_user


# ---------------------------------------------------------------------------
# Partition: account currency  -> valid {TRY, USD, EUR}, invalid: anything else
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("currency", ["TRY", "USD", "EUR"])
def test_supported_currency_is_accepted(client, auth_headers, currency):
    response = client.post(
        "/accounts",
        json={"account_type": "checking", "currency": currency},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["currency"] == currency


def test_currency_is_case_insensitive(client, auth_headers):
    """'try' should be normalised to 'TRY' (same valid class, different casing)."""
    response = client.post(
        "/accounts",
        json={"account_type": "checking", "currency": "try"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["currency"] == "TRY"


@pytest.mark.parametrize("currency", ["GBP", "JPY", "XYZ"])
def test_unsupported_currency_is_rejected(client, auth_headers, currency):
    response = client.post(
        "/accounts",
        json={"account_type": "checking", "currency": currency},
        headers=auth_headers,
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Partition: account_type -> valid {checking, savings}, invalid: anything else
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("account_type", ["checking", "savings"])
def test_supported_account_type_is_accepted(client, auth_headers, account_type):
    response = client.post(
        "/accounts",
        json={"account_type": account_type, "currency": "TRY"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["account_type"] == account_type


def test_unsupported_account_type_is_rejected(client, auth_headers):
    response = client.post(
        "/accounts",
        json={"account_type": "credit", "currency": "TRY"},
        headers=auth_headers,
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Partition: deposit amount data type -> valid: numeric string/number,
#            invalid: non-numeric string
# ---------------------------------------------------------------------------
def test_non_numeric_amount_is_rejected(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/deposit",
        json={"amount": "not-a-number"},
        headers=auth_headers,
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Partition: registration username length -> valid: len >= 3, invalid: len < 3
# ---------------------------------------------------------------------------
def test_username_with_valid_length_is_accepted(client):
    response = register_user(client, username="bob")
    assert response.status_code == 201


def test_username_shorter_than_minimum_is_rejected(client):
    response = register_user(client, username="ab")
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Partition: registration password length -> valid: len >= 8, invalid: len < 8
# ---------------------------------------------------------------------------
def test_password_with_valid_length_is_accepted(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "carol",
            "email": "carol@example.com",
            "full_name": "Carol Tester",
            "password": "12345678",
        },
    )
    assert response.status_code == 201


def test_password_shorter_than_minimum_is_rejected(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "dave",
            "email": "dave@example.com",
            "full_name": "Dave Tester",
            "password": "1234567",
        },
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Partition: registration email format -> valid: well-formed email,
#            invalid: missing '@'
# ---------------------------------------------------------------------------
def test_well_formed_email_is_accepted(client):
    response = register_user(client, username="erin", email="erin@example.com")
    assert response.status_code == 201


def test_malformed_email_is_rejected(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "frank",
            "email": "frank-at-example.com",
            "full_name": "Frank Tester",
            "password": "StrongPass123",
        },
    )
    assert response.status_code == 422
