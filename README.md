# Banking Payment System API

[![CI](https://github.com/okurenes/banking-payment-system/actions/workflows/ci.yml/badge.svg)](https://github.com/okurenes/banking-payment-system/actions)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Coverage](https://img.shields.io/badge/coverage-97%25-brightgreen)
![Tests](https://img.shields.io/badge/tests-65-blue)

A banking-style REST API built as a **QA portfolio project** — designed from the ground up to be thoroughly tested, not just to run. The codebase demonstrates real test engineering techniques: Boundary Value Analysis, Equivalence Partitioning, State Transition testing, and a 4-role QA review process.

> Reviewed iteratively by a simulated QA team: Test Engineer → Senior QA Engineer → QA Lead → QA Manager. See `docs/` for full artefacts.

---

## Features

- **JWT Authentication** — register, login, token-based access control
- **Account Management** — create accounts, list balances, query transaction history
- **Transactions** — deposit, withdraw, transfer with `Decimal` precision (2 d.p.)
- **Transfer Rules** — currency validation, daily limit enforcement (10,000)
- **Account State Machine** — `active` ⇄ `frozen` → `closed`
- **65 automated tests · 97% code coverage** · CI/CD via GitHub Actions

---

## Project Structure

```
app/
├── main.py          # FastAPI routes
├── models.py        # SQLAlchemy ORM (User, Account, Transaction)
├── schemas.py       # Pydantic request/response schemas
├── crud.py          # Business logic (deposit/withdraw/transfer/state-machine)
├── auth.py          # JWT + password hashing (pbkdf2_sha256)
└── exceptions.py    # Domain errors → HTTP status code mapping

tests/
├── conftest.py                       # Isolated in-memory SQLite + fixtures
├── test_auth.py                      # Authentication — happy path
├── test_accounts.py                  # Account operations — happy path
├── test_transactions.py              # Deposit/withdraw/transfer — happy path
├── test_negative_cases.py            # Negative & authorization tests
├── test_state_transitions.py         # Account state-transition tests
├── test_boundary_value_analysis.py   # BVA — boundary value analysis
└── test_equivalence_partitioning.py  # EP — equivalence partitioning

docs/
├── TEST_PLAN.md           # Test strategy, scope, entry/exit criteria
├── TRACEABILITY_MATRIX.md # Requirement ↔ test case mapping
└── BUG_REPORTS.md         # Bugs found and resolved during QA rounds

postman/
└── banking_api_collection.json  # Manual test collection
```

---

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Run the API

```bash
uvicorn app.main:app --reload
```

- API base: `http://127.0.0.1:8000`
- Interactive docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health check: `GET /health`

Uses `./banking.db` (SQLite) by default. To switch to PostgreSQL:

```bash
export DATABASE_URL="postgresql://user:pass@localhost:5432/banking"
```

---

## Run Tests

```bash
pytest
```

Runs all 65 tests against isolated, in-memory SQLite databases and generates a coverage report at `htmlcov/index.html`.

Run a single file:

```bash
pytest tests/test_boundary_value_analysis.py -v
```

---

## Example Usage (curl)

```bash
# 1) Register
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","full_name":"Demo User","password":"DemoPass123"}'

# 2) Login → get token
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -d "username=demo&password=DemoPass123" \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 3) Open an account
curl -X POST http://127.0.0.1:8000/accounts \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"account_type":"checking","currency":"USD"}'

# 4) Deposit funds (replace ACCOUNT_NUMBER from previous response)
curl -X POST http://127.0.0.1:8000/accounts/ACCOUNT_NUMBER/deposit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"amount":"500.00","description":"initial deposit"}'
```

---

## Postman

Import `postman/banking_api_collection.json` into Postman. The collection uses a `base_url` variable (default: `http://127.0.0.1:8000`). Run requests in order: Register → Login → Create Account → Deposit/Withdraw/Transfer.

---

## QA Process

This project was reviewed across four QA roles:

| Round | Role | Focus |
|---|---|---|
| 1 | Test Engineer | Happy-path functional tests |
| 1 | Senior QA Engineer | Negative scenarios, authorization, business rules |
| 2 | QA Lead | BVA / EP / State Transition techniques, CI/CD, test plan, traceability |
| 3 | QA Manager | Documentation, bug reports, Postman collection, sign-off |

See `docs/TEST_PLAN.md`, `docs/TRACEABILITY_MATRIX.md`, and `docs/BUG_REPORTS.md` for full artefacts.

---

## License

Portfolio / educational project — free to use.
