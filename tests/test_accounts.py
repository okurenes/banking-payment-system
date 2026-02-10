"""
Test Suite: Accounts
Author: Test Engineer (v1 - initial happy-path coverage)
"""


def test_create_account_returns_201_with_zero_balance(client, auth_headers):
    response = client.post(
        "/accounts",
        json={"account_type": "checking", "currency": "TRY"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["account_type"] == "checking"
    assert body["currency"] == "TRY"
    assert body["balance"] == "0.00"
    assert body["status"] == "active"
    assert body["account_number"].startswith("TR")


def test_list_accounts_returns_created_account(client, auth_headers):
    create_resp = client.post(
        "/accounts",
        json={"account_type": "savings", "currency": "USD"},
        headers=auth_headers,
    )
    account_number = create_resp.json()["account_number"]

    response = client.get("/accounts", headers=auth_headers)
    assert response.status_code == 200
    numbers = [a["account_number"] for a in response.json()]
    assert account_number in numbers


def test_get_account_balance(client, funded_account, auth_headers):
    response = client.get(
        f"/accounts/{funded_account['account_number']}/balance",
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["balance"] == "1000.00"
