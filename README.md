# FastAPI Google Auth & Paystack Payment API

A robust, modular, backend-only API implementation demonstrating secure **Google OAuth 2.0** authentication and **Paystack** payment integration. Built with **FastAPI**, **SQLAlchemy (Async)**, and **UV**.

---

## 🚀 Features

### 🔐 Authentication

* **Google OAuth 2.0:** Server-side flow using Authlib.
* **JWT Security:** Issues standard `Bearer` tokens (HS256) upon successful Google login.
* **User Management:** Automatically creates or updates users based on Google profile data.
* **Role/Scope Protection:** Endpoints secured via `HTTPBearer`.

### 💳 Payments (Paystack)

* **Initialization:** Generates secure authorization URLs for payment.
* **Idempotency:** UUID-based transaction references to prevent duplicate charges.
* **Verification:**
  * **Instant Callback:** Verifies payment status immediately upon user redirect.
  * **Webhooks:** Background updates using HMAC SHA512 signature verification for reliability.
* **History:** Users can view their own transaction history.

### 🏗 Architecture

* **Modular Design:** Domain-driven structure (`core`, `modules/auth`, `modules/payment`).
* **Async/Await:** Fully asynchronous database operations using `aiosqlite`.
* **Modern SQL:** Uses SQLAlchemy 2.0 syntax and UUIDs for Primary Keys.
* **Configuration:** Type-safe settings management with `pydantic-settings`.

---

## 🛠️ Tech Stack

* **Language:** Python 3.11+
* **Framework:** FastAPI
* **Package Manager:** UV
* **Database:** SQLite (Async via `aiosqlite`)
* **ORM:** SQLAlchemy
* **Auth:** Authlib, PyJWT
* **HTTP Client:** Httpx

---

## 📦 Installation & Setup

This project uses [uv](https://github.com/astral-sh/uv) for lightning-fast dependency management.

### 1. Clone the repository

```bash
git clone <repository-url>
cd backend-app
```

### 2. Install Dependencies

Initialize the virtual environment and install packages:

```bash
uv sync
```

Note: If you are building this from scratch without a lockfile, run:

```bash
uv add fastapi "uvicorn[standard]" pydantic-settings sqlalchemy aiosqlite httpx authlib itsdangerous pyjwt alembic
```

### 3. Environment Configuration

Create a `.env` file in the root directory:

```bash
touch .env
```

Add the following variables (fill in your real keys):

```ini
# --- App Security ---
SECRET_KEY=change_this_to_a_secure_random_string
ACCESS_TOKEN_EXPIRE_MINUTES=60
ALGORITHM=HS256

# --- Database ---
DATABASE_URL=sqlite+aiosqlite:///./app.db

# --- Google OAuth ---
# Get these from Google Cloud Console -> APIs & Services -> Credentials
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# --- Paystack ---
# Get these from Paystack Dashboard -> Settings -> API Keys
PAYSTACK_SECRET_KEY=sk_test_xxxxxxxxxxxxxxxxxxxx
```

### 4. Database Initialization

The application is configured to automatically create tables on startup if they do not exist.

To reset the database during development:

```bash
rm app.db
```

---

## ▶️ Running the Application

Start the development server with hot-reloading:

```bash
uv run uvicorn app.main:app --reload
```

* **API Root:** <http://localhost:8000>
* **Swagger Documentation:** <http://localhost:8000/docs>

---

## 🧪 Manual Testing Flow

Since this is a backend-only project, follow these steps to simulate the user journey using the browser and Swagger UI.

### Phase 1: Authentication

1. **Get Login URL:**
   * Open browser to `http://localhost:8000/auth/google`.
   * Note: In a real frontend app, you would fetch this URL via API and redirect `window.location`.

2. **Authenticate:**
   * Login with your Google Account.

3. **Capture Token:**
   * You will be redirected to the callback page showing a JSON response:

   ```json
   {
     "access_token": "eyJhbGciOiJIUzI1...",
     "token_type": "bearer",
     "user": { ... }
   }
   ```

   * Copy the `access_token` string.

4. **Authorize Swagger:**
   * Go to <http://localhost:8000/docs>.
   * Click the **Authorize** (Lock icon) button.
   * Paste the token into the Value box and click **Authorize**.

### Phase 2: Payments

1. **Initiate Payment:**
   * Use the `POST /payments/paystack/initiate` endpoint in Swagger.
   * Payload: `{"amount": 5000}` (50.00 NGN).
   * Copy the `authorization_url` from the response.

2. **Complete Transaction:**
   * Open the authorization URL in a new tab.
   * Select "Success" (if using a test card).

3. **Verify (The Callback):**
   * Paystack will redirect you back to `http://localhost:8000/payments/paystack/callback`.
   * This endpoint will:
     * Receive the reference.
     * Call Paystack to verify the transaction validity.
     * Update the database status to `success`.
     * Return the final transaction JSON.

4. **Check History:**
   * Use `GET /payments/history` in Swagger.
   * You should see your transaction with `"status": "success"`.

---

## 📂 Project Structure

```
app/
├── core/
│   ├── config.py          # Environment & Settings
│   ├── database.py        # DB Setup & Base Models
│   ├── security.py        # JWT generation & validation
│   └── oauth.py           # Authlib setup
├── modules/
│   ├── auth/              # Authentication Feature
│   │   ├── models.py      # User Model
│   │   ├── router.py      # Auth Endpoints
│   │   ├── schemas.py     # Pydantic Schemas
│   │   └── service.py     # User logic
│   └── payment/           # Payment Feature
│       ├── models.py      # Transaction Model
│       ├── router.py      # Payment Endpoints
│       ├── schemas.py     # Pydantic Schemas
│       └── service.py     # Paystack API & Webhook logic
└── main.py                # Application Entry Point
```

---

## 🛡️ Security Considerations

* **Webhooks:** The `/payments/paystack/webhook` endpoint enforces HMAC SHA512 signature verification. Even if the URL is public, only requests signed by Paystack are processed.
* **UUIDs:** All database Primary Keys are UUIDs, making it impossible to guess transaction or user IDs.
* **Scopes:** Endpoints use `HTTPBearer` security, ensuring only users with valid, signed JWTs can initiate payments or view history.

---

## 📜 API Reference

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/auth/google` | Get Google OAuth Redirect URL | ❌ |
| GET | `/auth/google/callback` | Exchange code for JWT | ❌ |
| POST | `/payments/paystack/initiate` | Start a payment | ✅ |
| POST | `/payments/paystack/webhook` | Paystack Event Listener | 🔐 (Signature) |
| GET | `/payments/paystack/callback` | Redirect handling & Verification | ❌ |
| GET | `/payments/history` | List user transactions | ✅ |
| GET | `/payments/{ref}/status` | Get specific transaction status | ✅ |
