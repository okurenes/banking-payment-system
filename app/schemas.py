from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import AccountStatus, AccountType, TransactionStatus, TransactionType


# ---------------------------------------------------------------------------
# Auth / User schemas
# ---------------------------------------------------------------------------
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None
    password: str = Field(..., min_length=8)


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------------------
# Account schemas
# ---------------------------------------------------------------------------
class AccountCreate(BaseModel):
    account_type: AccountType = AccountType.checking
    currency: str = Field(default="TRY", min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def currency_must_be_supported(cls, v: str) -> str:
        supported = {"TRY", "USD", "EUR"}
        v = v.upper()
        if v not in supported:
            raise ValueError(f"Unsupported currency '{v}'. Supported: {sorted(supported)}")
        return v


class BalanceOut(BaseModel):
    account_number: str
    balance: Decimal
    currency: str


class AccountOut(BaseModel):
    id: int
    account_number: str
    account_type: AccountType
    currency: str
    balance: Decimal
    status: AccountStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Transaction schemas
# ---------------------------------------------------------------------------
class AmountIn(BaseModel):
    amount: Decimal = Field(..., gt=0, max_digits=14, decimal_places=2)
    description: Optional[str] = Field(default=None, max_length=255)


class TransferIn(BaseModel):
    from_account_number: str
    to_account_number: str
    amount: Decimal = Field(..., gt=0, max_digits=14, decimal_places=2)
    description: Optional[str] = Field(default=None, max_length=255)

    @field_validator("to_account_number")
    @classmethod
    def accounts_must_differ(cls, v: str, info):
        from_account = info.data.get("from_account_number")
        if from_account is not None and v == from_account:
            raise ValueError("from_account_number and to_account_number must differ")
        return v


class TransactionOut(BaseModel):
    id: int
    account_id: int
    type: TransactionType
    amount: Decimal
    balance_after: Decimal
    related_account_id: Optional[int] = None
    description: Optional[str] = None
    status: TransactionStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
