"""Pydantic models used by the HTTP API."""

from pydantic import BaseModel, Field


class AccountResponse(BaseModel):
    id: int
    balance_paise: int


class AmountRequest(BaseModel):
    amount_paise: int = Field(gt=0)


class TransferRequest(BaseModel):
    from_account_id: int = Field(gt=0)
    to_account_id: int = Field(gt=0)
    amount_paise: int = Field(gt=0)

