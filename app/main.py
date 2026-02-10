from typing import List

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.auth import create_access_token, get_current_user
from app.database import Base, SessionLocal, engine, get_db
from app.exceptions import BankingError

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Banking Payment System API",
    description=(
        "Sample banking/payment API built as a QA test-automation portfolio project. "
        "Provides account management, deposits, withdrawals and transfers."
    ),
    version="1.0.0",
)


@app.exception_handler(BankingError)
async def banking_error_handler(request: Request, exc: BankingError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
@app.post("/auth/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED, tags=["auth"])
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    user = crud.create_user(db, user_in)
    return user


@app.post("/auth/login", response_model=schemas.Token, tags=["auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = crud.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username})
    return schemas.Token(access_token=access_token)


@app.get("/auth/me", response_model=schemas.UserOut, tags=["auth"])
def read_current_user(current_user: models.User = Depends(get_current_user)):
    return current_user


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------
@app.post(
    "/accounts",
    response_model=schemas.AccountOut,
    status_code=status.HTTP_201_CREATED,
    tags=["accounts"],
)
def create_account(
    account_in: schemas.AccountCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return crud.create_account(db, current_user, account_in)


@app.get("/accounts", response_model=List[schemas.AccountOut], tags=["accounts"])
def list_accounts(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return crud.get_user_accounts(db, current_user)


@app.get("/accounts/{account_number}", response_model=schemas.AccountOut, tags=["accounts"])
def get_account(
    account_number: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return account


@app.get("/accounts/{account_number}/balance", response_model=schemas.BalanceOut, tags=["accounts"])
def get_balance(
    account_number: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return {
        "account_number": account.account_number,
        "balance": account.balance,
        "currency": account.currency,
    }


@app.post("/accounts/{account_number}/freeze", response_model=schemas.AccountOut, tags=["accounts"])
def freeze_account(
    account_number: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return crud.freeze_account(db, account)


@app.post("/accounts/{account_number}/unfreeze", response_model=schemas.AccountOut, tags=["accounts"])
def unfreeze_account(
    account_number: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return crud.unfreeze_account(db, account)


@app.post("/accounts/{account_number}/close", response_model=schemas.AccountOut, tags=["accounts"])
def close_account(
    account_number: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return crud.close_account(db, account)


# ---------------------------------------------------------------------------
# Deposits / Withdrawals
# ---------------------------------------------------------------------------
@app.post(
    "/accounts/{account_number}/deposit",
    response_model=schemas.TransactionOut,
    status_code=status.HTTP_201_CREATED,
    tags=["transactions"],
)
def deposit(
    account_number: str,
    payload: schemas.AmountIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return crud.deposit(db, account, payload.amount, payload.description)


@app.post(
    "/accounts/{account_number}/withdraw",
    response_model=schemas.TransactionOut,
    status_code=status.HTTP_201_CREATED,
    tags=["transactions"],
)
def withdraw(
    account_number: str,
    payload: schemas.AmountIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return crud.withdraw(db, account, payload.amount, payload.description)


@app.get(
    "/accounts/{account_number}/transactions",
    response_model=List[schemas.TransactionOut],
    tags=["transactions"],
)
def list_transactions(
    account_number: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = crud.get_account_by_number(db, account_number)
    crud.ensure_owner(account, current_user)
    return crud.get_account_transactions(db, account)


# ---------------------------------------------------------------------------
# Transfers
# ---------------------------------------------------------------------------
@app.post(
    "/transfers",
    response_model=List[schemas.TransactionOut],
    status_code=status.HTTP_201_CREATED,
    tags=["transactions"],
)
def create_transfer(
    payload: schemas.TransferIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from_account = crud.get_account_by_number(db, payload.from_account_number)
    crud.ensure_owner(from_account, current_user)
    to_account = crud.get_account_by_number(db, payload.to_account_number)

    tx_out, tx_in = crud.transfer(db, from_account, to_account, payload.amount, payload.description)
    return [tx_out, tx_in]
