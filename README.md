# Meal Calorie Count API

A small FastAPI service that lets users register, log in, and request calorie estimates for a dish. It can talk to USDA FoodData Central when an API key is available, and falls back to a tiny built‑in sample when it isn’t. There’s a minimal HTML page at `/` for quick manual testing.

## What’s inside

- User registration and login with hashed passwords
- JWT bearer auth for protected endpoints
- Calorie lookup via USDA (with a small local cache) or sample data
- Rate limiting per client IP (in‑memory)
- SQLite by default; can point to PostgreSQL with `DATABASE_URL`
- CORS enabled for all origins (handy for demos)
- Pydantic v2 request/response models with validation
- Tiny HTML demo page using Jinja2 templates

## Tech stack

- FastAPI, Uvicorn
- SQLAlchemy 2.x
- Pydantic 2.x
- python-jose (JWT), passlib (password hashing)
- httpx (USDA calls)
- Jinja2 (templates)
- pytest (tests)

## Project layout

```
app/
  main.py          # FastAPI app and routes
  config.py        # Settings via environment variables
  database.py      # SQLAlchemy engine/session and Base
  models.py        # ORM models (User)
  schemas.py       # Pydantic models (requests/responses)
  security.py      # Password hashing + JWT utilities
  rate_limit.py    # Simple in-memory rate limiter
  cache.py         # Tiny TTL cache used by USDA client
  usda.py          # USDA search + calorie extraction logic
  templates/
    index.html     # Minimal in-browser demo
tests/
  test_api.py      # End-to-end happy-path tests
tools/
  extract_pdf_text.py
Docx/
Dockerfile
.dockerignore
requirements.txt
README.md
```

## Requirements

- Python 3.10+
- Windows, macOS, or Linux
- Optional: Docker (to run in a container)

## Configuration

Set configuration via environment variables. The app automatically loads a `.env` file from the project root if present. Defaults are fine for local use.

- APP_NAME: app display name (default: "Meal Calorie Count API")
- APP_ENV: environment label (default: "development")
- JWT_SECRET: secret used to sign JWTs (default: "change-this-secret")
- JWT_ALGORITHM: signing algorithm (default: "HS256")
- ACCESS_TOKEN_EXPIRE_MINUTES: token lifetime (default: 60)
- DATABASE_URL: SQLAlchemy URL. If not set, the app uses a local SQLite file `app.db` in the repo root
- USDA_API_KEY: your FoodData Central API key. If not provided, the app uses sample data
- USDA_PAGE_SIZE: max results to fetch from USDA (default: 5)
- RATE_LIMIT_MAX: requests allowed per window per client/key (default: 15)
- RATE_LIMIT_WINDOW_SECONDS: rate-limit window in seconds (default: 60)
- USE_FAKE_USDA: set to `1` to force sample data (default: `0`)

Example `.env`:

```
APP_NAME=Meal Calorie Count API
APP_ENV=development
JWT_SECRET=dev-secret-change-me
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
# DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/calories
USE_FAKE_USDA=1
# USDA_API_KEY=your-fooddata-central-key
USDA_PAGE_SIZE=5
RATE_LIMIT_MAX=15
RATE_LIMIT_WINDOW_SECONDS=60
```

Notes
- The rate limiter and cache are in-memory; they reset on process restart and are not suitable for multi-process/clustered deployments.

---

## Run locally (Windows CMD)

From the repository root:

```cmd
:: Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\activate.bat

:: Install dependencies
pip install -r requirements.txt

:: Optional: force sample data
set USE_FAKE_USDA=1

:: Start the server (reload for local dev)
python -m uvicorn app.main:app --reload --port 8000
```

Now visit:
- http://localhost:8000/ (minimal HTML UI)
- http://localhost:8000/docs (interactive API docs)

### API quickstart (Windows CMD)

1) Register

```cmd
curl -X POST http://localhost:8000/auth/register ^
  -H "Content-Type: application/json" ^
  -d "{\"firstName\":\"John\",\"lastName\":\"Doe\",\"email\":\"john@example.com\",\"password\":\"Secure123!\"}"
```

2) Login

```cmd
curl -X POST http://localhost:8000/auth/login ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"john@example.com\",\"password\":\"Secure123!\"}"
```

Copy the `accessToken` from the response.

3) Get calories (protected)

```cmd
set TOKEN=<paste accessToken here>
curl -X POST http://localhost:8000/get-calories ^
  -H "Authorization: Bearer %TOKEN%" ^
  -H "Content-Type: application/json" ^
  -d "{\"dishName\":\"chicken biryani\",\"servings\":2}"
```

---

## Run locally (macOS/Linux)

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Optional: force sample data
export USE_FAKE_USDA=1

# Start the server (reload for local dev)
python -m uvicorn app.main:app --reload --port 8000
```

Open:
- http://localhost:8000/
- http://localhost:8000/docs

### API quickstart (macOS/Linux)

```bash
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"firstName":"John","lastName":"Doe","email":"john@example.com","password":"Secure123!"}'

curl -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"john@example.com","password":"Secure123!"}'

TOKEN="<paste accessToken here>"
curl -X POST http://localhost:8000/get-calories \
  -H "Authorization: Bearer ${TOKEN}" \
  -H 'Content-Type: application/json' \
  -d '{"dishName":"chicken biryani","servings":2}'
```

---

## Run with Docker

Build the image:

```cmd
docker build -t meal-calorie-api .
```

Run it (SQLite inside the container):

```cmd
docker run -p 8000:8000 --name meal-calorie-api meal-calorie-api
```

Run with environment overrides (examples):

```cmd
docker run -p 8000:8000 -e USE_FAKE_USDA=1 -e JWT_SECRET=your-secret meal-calorie-api
```

Persist the SQLite DB on your host (Windows CMD uses %cd%, macOS/Linux uses $(pwd)):

```cmd
:: Windows CMD
docker run -p 8000:8000 -v "%cd%":/data -e DATABASE_URL=sqlite+pysqlite:////data/app.db meal-calorie-api
```

```bash
# macOS/Linux
docker run -p 8000:8000 -v "$(pwd)":/data -e DATABASE_URL=sqlite+pysqlite:////data/app.db meal-calorie-api
```

Open:
- http://localhost:8000/
- http://localhost:8000/docs

---

## Using PostgreSQL

Point SQLAlchemy at Postgres using a standard URL.

Windows CMD (single session):

```cmd
set DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/calories
python -m uvicorn app.main:app --reload --port 8000
```

macOS/Linux:

```bash
export DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/calories
python -m uvicorn app.main:app --reload --port 8000
```

The app will create the `users` table on startup if it doesn’t exist.

---

## Tests

```cmd
:: Windows CMD
python -m pytest -q
```

```bash
# macOS/Linux
python -m pytest -q
```

The tests set `USE_FAKE_USDA=1` and a test `JWT_SECRET` so they don’t hit the real USDA API.

---

## Notes and gotchas

- Passwords must include a mix of character types (basic check in `schemas.py`).
- CORS is wide open for convenience. Lock it down before deploying.
- The simple rate limiter is keyed by `client_ip:suffix` and runs in memory. For production, use a shared store (Redis) or a proper gateway.
- On Windows, avoid running the server and tests at the same time against the same `app.db` to prevent SQLite lock errors.

