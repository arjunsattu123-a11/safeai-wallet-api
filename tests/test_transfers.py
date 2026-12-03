import pytest
from fastapi.testclient import TestClient

from app.database import initialize_database
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = str(tmp_path / "wallet-test.db")
    monkeypatch.setenv("WALLET_DATABASE_PATH", database_path)
    initialize_database(database_path)
    with TestClient(app) as test_client:
        yield test_client


def create_account(client: TestClient) -> int:
    response = client.post("/accounts")
    assert response.status_code == 201
    return response.json()["id"]


def balance(client: TestClient, account_id: int) -> int:
    response = client.get(f"/accounts/{account_id}/balance")
    assert response.status_code == 200
    return response.json()["balance_paise"]


def test_successful_transfer_moves_paise_between_accounts(client: TestClient):
    sender_id = create_account(client)
    recipient_id = create_account(client)
    assert client.post(
        f"/accounts/{sender_id}/deposit", json={"amount_paise": 1000}
    ).status_code == 200

    response = client.post(
        "/transfers",
        json={
            "from_account_id": sender_id,
            "to_account_id": recipient_id,
            "amount_paise": 350,
        },
    )

    assert response.status_code == 200
    assert balance(client, sender_id) == 650
    assert balance(client, recipient_id) == 350


def test_transfer_with_insufficient_balance_is_refused_without_changes(
    client: TestClient,
):
    sender_id = create_account(client)
    recipient_id = create_account(client)
    assert client.post(
        f"/accounts/{sender_id}/deposit", json={"amount_paise": 200}
    ).status_code == 200

    response = client.post(
        "/transfers",
        json={
            "from_account_id": sender_id,
            "to_account_id": recipient_id,
            "amount_paise": 201,
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient balance"
    assert balance(client, sender_id) == 200
    assert balance(client, recipient_id) == 0

