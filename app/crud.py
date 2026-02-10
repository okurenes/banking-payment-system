import random
import string
from datetime import datetime, time, timezone
from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import hash_password, verify_password
from app.exceptions import (
    AccountNotActiveError,
    AccountNotFoundError,
    CurrencyMismatchError,
    DailyTransferLimitExceededError,
    DuplicateUserError,
    InsufficientFundsError,
    UnauthorizedAccountAccessError,
)

# Daily outgoing-transfer limit per account (used for boundary value test design).
DAILY_TRANSFER_LIMIT = Decimal("10000.00")


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def create_user(db: Session, user_in: schemas.UserCreate) -> models.User:
    existing = (
        db.query(models.User)
        .filter(
            (models.User.username == user_in.username)
            | (models.User.email == user_in.email)
        )
        .first()
    )
    if existing:
        raise DuplicateUserError("A user with this username or email already exists")

    user = models.User(
        username=user_in.username,
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=hash_password(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str) -> Optional[models.User]:
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------
def _generate_account_number(db: Session) -> str:
    while True:
        candidate = "TR" + "".join(random.choices(string.digits, k=10))
        exists = (
            db.query(models.Account)
            .filter(models.Account.account_number == candidate)
            .first()
        )
        if not exists:
            return candidate


def create_account(
    db: Session, owner: models.User, account_in: schemas.AccountCreate
) -> models.Account:
    account = models.Account(
        account_number=_generate_account_number(db),
        owner_id=owner.id,
        account_type=account_in.account_type,
        currency=account_in.currency,
        balance=Decimal("0.00"),
        status=models.AccountStatus.active,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def get_user_accounts(db: Session, owner: models.User) -> List[models.Account]:
    return (
        db.query(models.Account)
        .filter(models.Account.owner_id == owner.id)
        .order_by(models.Account.id)
        .all()
    )


def get_account_by_number(db: Session, account_number: str) -> models.Account:
    account = (
        db.query(models.Account)
        .filter(models.Account.account_number == account_number)
        .first()
    )
    if account is None:
        raise AccountNotFoundError(f"Account '{account_number}' not found")
    return account


def ensure_owner(account: models.Account, user: models.User) -> None:
    if account.owner_id != user.id:
        raise UnauthorizedAccountAccessError("You do not have access to this account")


def ensure_active(account: models.Account) -> None:
    if account.status != models.AccountStatus.active:
        raise AccountNotActiveError(
            f"Account '{account.account_number}' is {account.status.value} and cannot be used"
        )


def _transition_status(
    account: models.Account, target: models.AccountStatus, allowed_from: set, action_label: str
) -> models.Account:
    if account.status == target:
        raise AccountNotActiveError(f"Account '{account.account_number}' is already {target.value}")
    if account.status not in allowed_from:
        raise AccountNotActiveError(
            f"Cannot {action_label} account '{account.account_number}' "
            f"while it is {account.status.value}"
        )
    return account


def freeze_account(db: Session, account: models.Account) -> models.Account:
    _transition_status(
        account,
        models.AccountStatus.frozen,
        allowed_from={models.AccountStatus.active},
        action_label="freeze",
    )
    account.status = models.AccountStatus.frozen
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def unfreeze_account(db: Session, account: models.Account) -> models.Account:
    _transition_status(
        account,
        models.AccountStatus.active,
        allowed_from={models.AccountStatus.frozen},
        action_label="unfreeze",
    )
    account.status = models.AccountStatus.active
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def close_account(db: Session, account: models.Account) -> models.Account:
    _transition_status(
        account,
        models.AccountStatus.closed,
        allowed_from={models.AccountStatus.active, models.AccountStatus.frozen},
        action_label="close",
    )
    if account.balance != Decimal("0.00"):
        raise InsufficientFundsError(
            "Account balance must be 0.00 before it can be closed "
            f"(current balance: {account.balance})"
        )
    account.status = models.AccountStatus.closed
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


# ---------------------------------------------------------------------------
# Transactions
# ---------------------------------------------------------------------------
def get_account_transactions(db: Session, account: models.Account) -> List[models.Transaction]:
    return (
        db.query(models.Transaction)
        .filter(models.Transaction.account_id == account.id)
        .order_by(models.Transaction.id.desc())
        .all()
    )


def deposit(
    db: Session, account: models.Account, amount: Decimal, description: Optional[str] = None
) -> models.Transaction:
    ensure_active(account)

    account.balance = account.balance + amount
    tx = models.Transaction(
        account_id=account.id,
        type=models.TransactionType.deposit,
        amount=amount,
        balance_after=account.balance,
        description=description,
        status=models.TransactionStatus.completed,
    )
    db.add(account)
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def withdraw(
    db: Session, account: models.Account, amount: Decimal, description: Optional[str] = None
) -> models.Transaction:
    ensure_active(account)

    if amount > account.balance:
        raise InsufficientFundsError(
            f"Insufficient funds: balance {account.balance}, requested {amount}"
        )

    account.balance = account.balance - amount
    tx = models.Transaction(
        account_id=account.id,
        type=models.TransactionType.withdrawal,
        amount=amount,
        balance_after=account.balance,
        description=description,
        status=models.TransactionStatus.completed,
    )
    db.add(account)
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def _today_transferred_out_total(db: Session, account: models.Account) -> Decimal:
    now = datetime.now(timezone.utc)
    start_of_day = datetime.combine(now.date(), time.min, tzinfo=timezone.utc)

    total = (
        db.query(func.coalesce(func.sum(models.Transaction.amount), 0))
        .filter(
            models.Transaction.account_id == account.id,
            models.Transaction.type == models.TransactionType.transfer_out,
            models.Transaction.status == models.TransactionStatus.completed,
            models.Transaction.created_at >= start_of_day,
        )
        .scalar()
    )
    return Decimal(total)


def transfer(
    db: Session,
    from_account: models.Account,
    to_account: models.Account,
    amount: Decimal,
    description: Optional[str] = None,
) -> Tuple[models.Transaction, models.Transaction]:
    ensure_active(from_account)
    ensure_active(to_account)

    if from_account.id == to_account.id:
        raise InsufficientFundsError("Cannot transfer to the same account")

    if from_account.currency != to_account.currency:
        raise CurrencyMismatchError(
            f"Currency mismatch: {from_account.currency} -> {to_account.currency}"
        )

    if amount > from_account.balance:
        raise InsufficientFundsError(
            f"Insufficient funds: balance {from_account.balance}, requested {amount}"
        )

    already_transferred = _today_transferred_out_total(db, from_account)
    if already_transferred + amount > DAILY_TRANSFER_LIMIT:
        raise DailyTransferLimitExceededError(
            f"Daily transfer limit of {DAILY_TRANSFER_LIMIT} {from_account.currency} exceeded "
            f"(already transferred {already_transferred} today)"
        )

    from_account.balance -= amount
    to_account.balance += amount

    tx_out = models.Transaction(
        account_id=from_account.id,
        type=models.TransactionType.transfer_out,
        amount=amount,
        balance_after=from_account.balance,
        related_account_id=to_account.id,
        description=description,
        status=models.TransactionStatus.completed,
    )
    tx_in = models.Transaction(
        account_id=to_account.id,
        type=models.TransactionType.transfer_in,
        amount=amount,
        balance_after=to_account.balance,
        related_account_id=from_account.id,
        description=description,
        status=models.TransactionStatus.completed,
    )

    db.add_all([from_account, to_account, tx_out, tx_in])
    db.commit()
    db.refresh(tx_out)
    db.refresh(tx_in)
    return tx_out, tx_in
