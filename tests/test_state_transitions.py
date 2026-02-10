"""
Test Suite: Account Status State Transitions
Author: QA Lead (revision round 2)

Account status state machine:

    [active] --freeze--> [frozen]
    [frozen] --unfreeze--> [active]
    [active] --close--> [closed]   (requires balance == 0.00)
    [frozen] --close--> [closed]   (requires balance == 0.00)
    [closed] is terminal: no further transitions allowed.

Each test below corresponds to one edge/transition of the state diagram,
covering both valid transitions and invalid transition attempts.
"""


# ---------------------------------------------------------------------------
# Valid transitions
# ---------------------------------------------------------------------------
def test_active_to_frozen_via_freeze(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "frozen"


def test_frozen_to_active_via_unfreeze(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers)

    response = client.post(
        f"/accounts/{empty_account['account_number']}/unfreeze", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "active"


def test_active_to_closed_via_close_with_zero_balance(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/close", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_frozen_to_closed_via_close_with_zero_balance(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers)

    response = client.post(
        f"/accounts/{empty_account['account_number']}/close", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "closed"


# ---------------------------------------------------------------------------
# Invalid transitions
# ---------------------------------------------------------------------------
def test_cannot_freeze_an_already_frozen_account(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers)

    response = client.post(
        f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers
    )
    assert response.status_code == 400
    assert "already frozen" in response.json()["detail"].lower()


def test_cannot_unfreeze_an_active_account(client, empty_account, auth_headers):
    response = client.post(
        f"/accounts/{empty_account['account_number']}/unfreeze", headers=auth_headers
    )
    assert response.status_code == 400


def test_cannot_close_account_with_nonzero_balance(client, funded_account, auth_headers):
    response = client.post(
        f"/accounts/{funded_account['account_number']}/close", headers=auth_headers
    )
    assert response.status_code == 400
    assert "balance" in response.json()["detail"].lower()


def test_closed_account_cannot_be_frozen(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/close", headers=auth_headers)

    response = client.post(
        f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers
    )
    assert response.status_code == 400


def test_closed_account_cannot_be_unfrozen(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/close", headers=auth_headers)

    response = client.post(
        f"/accounts/{empty_account['account_number']}/unfreeze", headers=auth_headers
    )
    assert response.status_code == 400


def test_closed_account_cannot_be_closed_again(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/close", headers=auth_headers)

    response = client.post(
        f"/accounts/{empty_account['account_number']}/close", headers=auth_headers
    )
    assert response.status_code == 400
    assert "already closed" in response.json()["detail"].lower()


def test_frozen_account_rejects_deposit_and_withdraw(client, empty_account, auth_headers):
    client.post(f"/accounts/{empty_account['account_number']}/freeze", headers=auth_headers)

    deposit_resp = client.post(
        f"/accounts/{empty_account['account_number']}/deposit",
        json={"amount": "10.00"},
        headers=auth_headers,
    )
    withdraw_resp = client.post(
        f"/accounts/{empty_account['account_number']}/withdraw",
        json={"amount": "10.00"},
        headers=auth_headers,
    )

    assert deposit_resp.status_code == 400
    assert withdraw_resp.status_code == 400
