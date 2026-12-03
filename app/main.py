"""HTTP endpoints for creating and funding paise-denominated wallets."""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status

from app.database import connect, initialize_database
from app.schemas import AccountResponse, AmountRequest, TransferRequest


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="Wallet API", lifespan=lifespan)


@app.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def create_account() -> AccountResponse:
    with connect() as connection:
        cursor = connection.execute("INSERT INTO accounts DEFAULT VALUES")
        account_id = cursor.lastrowid
    return AccountResponse(id=account_id, balance_paise=0)


@app.get("/accounts/{account_id}/balance", response_model=AccountResponse)
def read_balance(account_id: int) -> AccountResponse:
    with connect() as connection:
        account = connection.execute(
            "SELECT id, balance_paise FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return AccountResponse(**dict(account))


@app.post("/accounts/{account_id}/deposit", response_model=AccountResponse)
def deposit(account_id: int, request: AmountRequest) -> AccountResponse:
    with connect() as connection:
        cursor = connection.execute(
            "UPDATE accounts SET balance_paise = balance_paise + ? WHERE id = ?",
            (request.amount_paise, account_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Account not found")
        account = connection.execute(
            "SELECT id, balance_paise FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
    return AccountResponse(**dict(account))


@app.post("/transfers", response_model=dict[str, str])
def transfer(request: TransferRequest) -> dict[str, str]:
    if request.from_account_id == request.to_account_id:
        raise HTTPException(status_code=400, detail="Accounts must be different")

    connection = connect()
    try:
        # Acquire the write lock before checking funds so concurrent transfers
        # cannot both spend the same balance.
        connection.execute("BEGIN IMMEDIATE")
        sender = connection.execute(
            "SELECT balance_paise FROM accounts WHERE id = ?",
            (request.from_account_id,),
        ).fetchone()
        recipient = connection.execute(
            "SELECT id FROM accounts WHERE id = ?", (request.to_account_id,)
        ).fetchone()

        if sender is None or recipient is None:
            raise HTTPException(status_code=404, detail="Account not found")
        if sender["balance_paise"] < request.amount_paise:
            raise HTTPException(status_code=409, detail="Insufficient balance")

        connection.execute(
            "UPDATE accounts SET balance_paise = balance_paise - ? WHERE id = ?",
            (request.amount_paise, request.from_account_id),
        )
        connection.execute(
            "UPDATE accounts SET balance_paise = balance_paise + ? WHERE id = ?",
            (request.amount_paise, request.to_account_id),
        )
        connection.commit()
        return {"detail": "Transfer completed"}
    except (HTTPException, sqlite3.Error):
        connection.rollback()
        raise
    finally:
        connection.close()

