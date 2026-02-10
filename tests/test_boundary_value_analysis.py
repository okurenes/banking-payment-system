"""
Test Suite: Boundary Value Analysis (BVA)
Author: QA Lead (revision round 2)

ISTQB Boundary Value Analysis applied to two numeric boundaries:

  1. Transaction amount must be > 0, with at most 2 decimal places.
     Boundary around 0: {-0.01, 0.00, 0.01}

  2. Daily outgoing transfer limit per account = 10,000.00.
     Boundary around the limit: {9999.99, 10000.00, 10000.01}
"""
from decimal import Decimal


# ---------------------------------------------------------------------------
# Boundary: amount > 0
# ---------------------------------------------------------------------------
def test_deposit_amount_just_below_zero_is_rejected(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/deposit",
        json={"amount": "-0.01"},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_deposit_amount_of_exactly_zero_is_rejected(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/deposit",
        json={"amount": "0.00"},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_deposit_amount_of_smallest_valid_unit_is_accepted(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/deposit",
        json={"amount": "0.01"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["balance_after"] == "0.01"


# ---------------------------------------------------------------------------
# Boundary: withdrawal amount vs. account balance
# ---------------------------------------------------------------------------
def test_withdraw_amount_equal_to_balance_is_accepted(client, funded_account, auth_headers):
    """funded_account has a balance of exactly 1000.00."""
    response = client.post(
        f"/accounts/{funded_account['account_number']}/withdraw",
        json={"amount": "1000.00"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["balance_after"] == "0.00"


def test_withdraw_amount_one_cent_over_balance_is_rejected(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/withdraw",
        json={"amount": "1000.01"},
        headers=auth_headers,
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# Boundary: daily outgoing-transfer limit (10,000.00)
# ---------------------------------------------------------------------------
def _open_and_fund(client, auth_headers, amount: str):
    resp = client.post(
        "/accounts", json={"account_type": "checking", "currency": "TRY"}, headers=auth_headers
    )
    account = resp.json()
    client.post(
        f"/accounts/{account['account_number']}/deposit",
        json={"amount": amount},
        headers=auth_headers,
    )
    return account


def test_transfer_just_below_daily_limit_is_accepted(client, auth_headers):
    source = _open_and_fund(client, auth_headers, "20000.00")
    dest = _open_and_fund(client, auth_headers, "0.00")

    response = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "9999.99",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201


def test_transfer_of_exactly_daily_limit_is_accepted(client, auth_headers):
    source = _open_and_fund(client, auth_headers, "20000.00")
    dest = _open_and_fund(client, auth_headers, "0.00")

    response = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "10000.00",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    tx_out, _ = response.json()
    assert tx_out["balance_after"] == "10000.00"


def test_transfer_one_cent_over_daily_limit_is_rejected(client, auth_headers):
    source = _open_and_fund(client, auth_headers, "20000.00")
    dest = _open_and_fund(client, auth_headers, "0.00")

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


def test_two_transfers_summing_to_just_over_daily_limit_is_rejected(client, auth_headers):
    """9999.99 + 0.02 = 10000.01 -> second transfer must be rejected."""
    source = _open_and_fund(client, auth_headers, "20000.00")
    dest = _open_and_fund(client, auth_headers, "0.00")

    first = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "9999.99",
        },
        headers=auth_headers,
    )
    assert first.status_code == 201

    second = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "0.02",
        },
        headers=auth_headers,
    )
    assert second.status_code == 400
    assert "daily" in second.json()["detail"].lower()


def test_two_transfers_summing_to_exactly_daily_limit_is_accepted(client, auth_headers):
    """9999.99 + 0.01 = 10000.00 -> second transfer should be accepted (boundary)."""
    source = _open_and_fund(client, auth_headers, "20000.00")
    dest = _open_and_fund(client, auth_headers, "0.00")

    first = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "9999.99",
        },
        headers=auth_headers,
    )
    assert first.status_code == 201

    second = client.post(
        "/transfers",
        json={
            "from_account_number": source["account_number"],
            "to_account_number": dest["account_number"],
            "amount": "0.01",
        },
        headers=auth_headers,
    )
    assert second.status_code == 201
    tx_out, _ = second.json()
    assert Decimal(tx_out["balance_after"]) == Decimal("10000.00")
