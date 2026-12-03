# Wallet API

A small FastAPI wallet service. All amounts are integer paise; for example, `125` means ₹1.25.

## Run

```bash
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The service stores data in `wallet.db` in the project directory. Set `WALLET_DATABASE_PATH` to use a different SQLite file.

## Test

```bash
pytest
```

## Endpoints

- `POST /accounts` creates an empty account.
- `POST /accounts/{account_id}/deposit` accepts `{"amount_paise": 500}`.
- `GET /accounts/{account_id}/balance` reads an account balance.
- `POST /transfers` accepts `{"from_account_id": 1, "to_account_id": 2, "amount_paise": 200}`.

Transfers are atomic: the sender is checked before either balance changes, and insufficient funds return HTTP 409. SQLite data survives service restarts.
