import enum

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class AccountType(str, enum.Enum):
    checking = "checking"
    savings = "savings"


class AccountStatus(str, enum.Enum):
    active = "active"
    frozen = "frozen"
    closed = "closed"


class TransactionType(str, enum.Enum):
    deposit = "deposit"
    withdrawal = "withdrawal"
    transfer_in = "transfer_in"
    transfer_out = "transfer_out"


class TransactionStatus(str, enum.Enum):
    completed = "completed"
    failed = "failed"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    accounts = relationship("Account", back_populates="owner", cascade="all, delete-orphan")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    account_number = Column(String(20), unique=True, index=True, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    account_type = Column(Enum(AccountType), nullable=False, default=AccountType.checking)
    currency = Column(String(3), nullable=False, default="TRY")
    balance = Column(Numeric(precision=14, scale=2), nullable=False, default=0)
    status = Column(Enum(AccountStatus), nullable=False, default=AccountStatus.active)
    created_at = Column(DateTime, server_default=func.now())

    owner = relationship("User", back_populates="accounts")
    transactions = relationship(
        "Transaction",
        back_populates="account",
        foreign_keys="Transaction.account_id",
        cascade="all, delete-orphan",
    )


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    amount = Column(Numeric(precision=14, scale=2), nullable=False)
    balance_after = Column(Numeric(precision=14, scale=2), nullable=False)
    related_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    description = Column(String(255), nullable=True)
    status = Column(Enum(TransactionStatus), nullable=False, default=TransactionStatus.completed)
    created_at = Column(DateTime, server_default=func.now())

    account = relationship("Account", back_populates="transactions", foreign_keys=[account_id])
