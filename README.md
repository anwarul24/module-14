# Mini Bank Management System API

A RESTful Mini Bank Management System built with **Django** and **Django REST Framework (DRF)** using **JWT authentication**. Customers can register, manage their profiles, open Savings or Current bank accounts, deposit and withdraw funds, transfer money between accounts, view paginated and filterable transaction histories, and download CSV account statements. Staff/admin users can inspect all customers, accounts, and transactions and manage account statuses.

---

![Logo](screenshots/home.png)

## Features

### Core Requirements
- **Customer Authentication & Profiles**: Registration, JWT login/refresh, view and update own profile, strict access isolation between customers.
- **Bank Account Management**: Create `SAVINGS` or `CURRENT` accounts with auto-generated unique 12-digit account numbers, inspect own accounts, and check balances.
- **Deposits & Withdrawals**: Positive-amount validation (`DecimalField`), insufficient-balance protection, atomic updates, and transaction recording.
- **Money Transfers**: Atomic transfers between accounts (by account ID or account number), same-account transfer prevention, sufficient-funds verification, and consistent balance updates.
- **Transaction History**: Paginated history scoped to the authenticated customer's accounts, filterable by `transaction_type` and `account_id` / `account_number`.
- **Admin Management**: Staff-only endpoints to view all customers, accounts, and transaction records, and update customer/account status (`ACTIVE`, `FROZEN`, `CLOSED`).

### Bonus Features Included
- **Date Range Filtering**: Filter transactions with `start_date` and `end_date` (`YYYY-MM-DD`).
- **Daily Withdrawal Limits**: Configurable per-account `daily_withdrawal_limit` (default `5000.00`).
- **Downloadable Account Statement**: Export an account's statement as a CSV file (`GET /api/accounts/<id>/statement/`).
- **Automated Unit & Integration Tests**: Comprehensive test suite in `users/tests.py` and `banking/tests.py`.
- **Postman Collection**: Ready-to-import `postman_collection.json` covering all endpoints.

---

## Project Structure

```text
M14/
├── bank_system/          # Django project settings and root URL routing
├── users/                # Custom Customer model, auth, profile, and admin customer views
├── banking/              # BankAccount & Transaction models, atomic services, filters, views
├── manage.py
├── requirements.txt
├── postman_collection.json
└── README.md
```

---

## Installation & Setup

### 1. Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure PostgreSQL & Environment Variables

1. Create a PostgreSQL database (for example, `mini_bank_db`) in pgAdmin or `psql`:
   ```sql
   CREATE DATABASE mini_bank_db;
   ```
2. Copy `.env.example` to `.env` and fill in your PostgreSQL credentials:
   ```powershell
   Copy-Item .env.example .env
   ```
   Variables in `.env`:
   - `POSTGRES_DB` (default: `mini_bank_db`)
   - `POSTGRES_USER` (default: `postgres`)
   - `POSTGRES_PASSWORD` (your PostgreSQL password)
   - `POSTGRES_HOST` (default: `localhost`)
   - `POSTGRES_PORT` (default: `5432`)
   - `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
   - Optional: set `USE_SQLITE=True` if you want to run tests locally without PostgreSQL.

### 4. Apply Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create an Admin (Superuser) Account (Optional)

```bash
python manage.py createsuperuser
```

### 6. Run the Development Server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/api/`.

---

## Running Tests

```bash
python manage.py test -v 2
```

---

## API Endpoints Reference

All private endpoints require the header:
```http
Authorization: Bearer <access_token>
```

### Authentication & Profile

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register/` | Register a new customer | Public |
| `POST` | `/api/auth/login/` | Log in and obtain JWT tokens | Public |
| `POST` | `/api/auth/token/refresh/` | Refresh JWT access token | Public |
| `GET` | `/api/profile/` | View own profile | Customer |
| `PATCH` | `/api/profile/` | Update own profile | Customer |

#### Register Example (`POST /api/auth/register/`)
```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "StrongPassword123!",
  "password_confirm": "StrongPassword123!",
  "first_name": "Alice",
  "last_name": "Smith",
  "phone_number": "01700000001",
  "address": "123 Main Street"
}
```

#### Login Example (`POST /api/auth/login/`)
```json
{
  "username": "alice",
  "password": "StrongPassword123!"
}
```

---

### Bank Accounts

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/accounts/` | List own bank accounts (paginated) | Owner |
| `POST` | `/api/accounts/` | Create a new bank account (`SAVINGS` or `CURRENT`) | Customer |
| `GET` | `/api/accounts/<id>/` | View own account details | Owner |
| `GET` | `/api/accounts/<id>/balance/` | Check own account balance | Owner |
| `GET` | `/api/accounts/<id>/statement/` | Download CSV account statement (`?start_date=&end_date=`) | Owner |

#### Create Account Example (`POST /api/accounts/`)
```json
{
  "account_type": "SAVINGS",
  "daily_withdrawal_limit": "5000.00"
}
```

---

### Transactions

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `POST` | `/api/transactions/deposit/` | Deposit money into own account | Owner |
| `POST` | `/api/transactions/withdraw/` | Withdraw money from own account | Owner |
| `POST` | `/api/transactions/transfer/` | Transfer money to another account | Owner |
| `GET` | `/api/transactions/` | View paginated transaction history | Customer |

#### Deposit / Withdraw Example (`POST /api/transactions/deposit/` or `/withdraw/`)
You may identify the account by `account_id` or `account_number`:
```json
{
  "account_id": 1,
  "amount": "500.00",
  "description": "Initial deposit"
}
```

#### Transfer Example (`POST /api/transactions/transfer/`)
```json
{
  "from_account_id": 1,
  "to_account_number": "101234567890",
  "amount": "150.00",
  "description": "Rent split"
}
```

#### Transaction History Filters (`GET /api/transactions/`)
- `transaction_type`: `DEPOSIT`, `WITHDRAWAL`, or `TRANSFER`
- `start_date`: `YYYY-MM-DD`
- `end_date`: `YYYY-MM-DD`
- `account_id` or `account_number`: Filter to a specific account
- `page` and `page_size`: Pagination controls (default `page_size=10`, max `100`)

Example:
```text
GET /api/transactions/?transaction_type=TRANSFER&start_date=2026-01-01&end_date=2026-12-31&page=1
```

---

### Admin Management (Staff / Superuser Only)

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/admin/customers/` | List all customers | Admin |
| `GET` / `PATCH` | `/api/admin/customers/<id>/` | View or update a customer (`is_active`, etc.) | Admin |
| `GET` | `/api/admin/accounts/` | List all bank accounts | Admin |
| `GET` / `PATCH` | `/api/admin/accounts/<id>/` | View or update account `status` / `daily_withdrawal_limit` | Admin |
| `GET` | `/api/admin/transactions/` | List all transactions (supports filters) | Admin |
| `GET` | `/api/admin/transactions/<id>/` | View any transaction record | Admin |

---

## Testing with Postman

1. Open **Postman** and click **Import**.
2. Select [`postman_collection.json`](postman_collection.json) from the repository root.
3. Start the Django server (`python manage.py runserver`).
4. Run **Auth -> Register Customer** and **Auth -> Login** (the login test script automatically saves `access_token` and `refresh_token` into collection variables).
5. Run the remaining requests in **Accounts**, **Transactions**, and **Admin**.
