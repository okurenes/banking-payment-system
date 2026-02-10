"""
Test Suite: Transactions (deposit / withdraw / transfer)
Author: Test Engineer (v1 - initial happy-path coverage)
"""


def test_deposit_increases_balance(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/deposit",
        json={"amount": "250.50", "description": "salary"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["type"] == "deposit"
    assert body["amount"] == "250.50"
    assert body["balance_after"] == "1250.50"


def test_withdraw_decreases_balance(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/withdraw",
        json={"amount": "100.00", "description": "ATM withdrawal"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["type"] == "withdrawal"
    assert body["balance_after"] == "900.00"


def test_transfer_between_two_accounts(client, funded_account, auth_headers):
    second_resp = client.post(
        "/accounts",
        json={"account_type": "savings", "currency": "TRY"},
        headers=auth_headers,
    )
    second_account = second_resp.json()

    response = client.post(
        "/transfers",
        json={
            "from_account_number": funded_account["account_number"],
            "to_account_number": second_account["account_number"],
            "amount": "300.00",
            "description": "move to savings",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    tx_out, tx_in = response.json()
    assert tx_out["type"] == "transfer_out"
    assert tx_out["balance_after"] == "700.00"
    assert tx_in["type"] == "transfer_in"
    assert tx_in["balance_after"] == "300.00"


def test_transaction_history_lists_deposit(client, funded_account, auth_headers):
    response = client.get(
        f"/accounts/{funded_account['account_number']}/transactions",
        headers=auth_headers,
    )
    assert response.status_code == 200
    types = [t["type"] for t in response.json()]
    assert "deposit" in types
