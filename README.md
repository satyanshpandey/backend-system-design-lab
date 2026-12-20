# ShopSphere: Backend System Design Lab

ShopSphere is a learning project: an online shop backend built with Python and
FastAPI. It is a place to practice important backend and system-design ideas
one feature at a time. The code is split into clear parts, but it runs as one
application so it is easier to learn before adding distributed services.

> **Project status:** the first milestone is implemented. Authentication,
> product catalog, database migrations, containers, and tests work. Checkout,
> payments, Redis caching, background jobs, and the other roadmap features
> have not been built yet. Their planned order and concepts are described in
> [`docs/learning-guide.md`](docs/learning-guide.md).

## What this project can do today

- Create a customer account and safely store a password hash (not the password).
- Log in and receive a short-lived access token and a refresh token.
- Use a refresh token to get a new pair; the old refresh token cannot be reused.
- Log out by revoking a refresh token.
- Read the current user's profile using an access token.
- List, search, and read active products.
- Create or update products only when logged in as an admin.
- Detect when an admin tries to overwrite a product changed by someone else.
- Check whether the app is alive and whether its database is ready.
- Start the API and its PostgreSQL and Redis containers with Docker Compose.

**Not implemented yet:** shopping carts, inventory reservations, orders,
discounts, payment-provider integration, email/SMS notifications, background
workers, caching, rate limits, dashboards, Kubernetes, and production
deployment. Redis runs in Docker Compose but the API does not use it yet.

## Before you start

Recommended: install **Git**, **Docker Desktop** (or Docker Engine with Docker
Compose), and **Python 3.12 or newer**. Docker is the easiest way to run the
whole project. You do not need to install PostgreSQL or Redis separately when
using Docker Compose.

## Get a copy and start it

To let anyone clone the project without signing in, the repository must be
public. If it is private, only you and invited collaborators can clone it.
The clone command is:

```bash
git clone https://github.com/satyanshpandey/backend-system-design-lab.git
cd backend-system-design-lab
cp .env.example .env
docker compose up --build
```

In plain language:

1. `git clone` downloads the project to your computer.
2. `cp .env.example .env` creates your local settings file.
3. `docker compose up --build` builds the API container and starts the API,
   PostgreSQL database, and Redis.
4. On startup, the API runs the database migration so the required tables exist.

Keep that terminal open while using the app. Open these addresses in a browser:

- API documentation and a page for trying endpoints: <http://localhost:8000/docs>
- Liveness check: <http://localhost:8000/health/live>
- Database readiness check: <http://localhost:8000/health/ready>

To stop the app, press `Ctrl+C`, then run `docker compose down`. The database
data is stored in a Docker volume, so stopping the containers does not erase
it. The example secret is only for local learning; replace it before any
deployment.

## Try the API

You can use the interactive page at `/docs`, or send these requests from a
terminal. Replace `localhost:8000` only if you changed the port.

### 1. Create a customer account

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"student@example.com","password":"LearningPassword123!"}'
```

The password must be at least 12 characters. The response includes the user
profile, but never the password or its stored hash.

### 2. Log in

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"student@example.com","password":"LearningPassword123!"}'
```

The response contains `access_token` and `refresh_token`. Copy the
`access_token`; the next request uses it to prove who you are.

### 3. View your profile

Replace `PASTE_ACCESS_TOKEN_HERE` with the access token from the login response:

```bash
curl http://localhost:8000/api/v1/users/me \
  -H 'Authorization: Bearer PASTE_ACCESS_TOKEN_HERE'
```

Access tokens expire after a short time. Log in again or use the refresh
endpoint to obtain a new one.

### 4. Create an admin and add a product

New signups are customers, so they cannot write to the product catalog. Create
an admin from another terminal:

```bash
docker compose exec api python -m app.cli create-admin admin@example.com
```

The command asks for an admin password in the terminal. Then log in as that
admin using the login request above and use its access token:

```bash
curl -X POST http://localhost:8000/api/v1/products \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer PASTE_ADMIN_ACCESS_TOKEN_HERE' \
  -d '{"sku":"BOOK-001","name":"Systems Design","description":"A sample product","price_cents":2500,"stock_count":5}'
```

`price_cents` is the price in cents: `2500` means `$25.00`. A customer can list
the product at `GET /api/v1/products`.

## What the backend concepts mean here

| Concept | In simple terms | Where it is used |
| --- | --- | --- |
| Password hashing | Store a one-way scrambled password, not the original | `app/core/security.py`, registration/login |
| JWT access token | A signed, short-lived pass carried with protected requests | Login and `GET /api/v1/users/me` |
| Refresh session | A longer-lived credential that can be replaced or cancelled | `refresh_sessions` table and `/auth/refresh`, `/auth/logout` |
| Role-based access | Different account types get different permissions | Admin-only product create/update |
| Database migration | A recorded, repeatable change to the database structure | `migrations/` and `alembic` |
| Pagination | Return a manageable section of a large list instead of everything | `GET /api/v1/products?limit=20&offset=0` |
| Optimistic concurrency | Detect that data changed before saving your edit | Product `version` field; stale edits return HTTP 409 |
| Health checks | Tell whether the app runs and whether it can reach its database | `/health/live` and `/health/ready` |
| Dependency injection | Give a request the database/auth helpers it needs | `app/api/dependencies.py`, `app/db.py` |
| Automated tests | Check important behavior without manually clicking through it | `tests/` and GitHub Actions |

These features are deliberately small examples of larger ideas. The learning
guide explains the tradeoffs and the next step for each concept.

## Where to find things in the code

| File or folder | What it does |
| --- | --- |
| `app/main.py` | Creates the FastAPI application and connects the route groups. |
| `app/api/routes/auth.py` | Registration, login, refresh, and logout endpoints. |
| `app/api/routes/users.py` | The endpoint that returns the signed-in user's profile. |
| `app/api/routes/products.py` | Product listing, search, and admin product changes. |
| `app/api/routes/health.py` | Liveness and database-readiness checks. |
| `app/api/dependencies.py` | Checks access tokens and enforces admin-only access. |
| `app/schemas.py` | Checks incoming data and shapes outgoing API responses. |
| `app/models.py` | Describes the user, refresh-session, and product database tables. |
| `app/db.py` | Creates database connections and request-scoped sessions. |
| `app/core/config.py` | Reads settings such as the database URL and token lifetime. |
| `app/core/security.py` | Password hashing and access/refresh token helpers. |
| `app/cli.py` | Small terminal command for creating or promoting an admin. |
| `migrations/` and `alembic.ini` | Versioned database table changes. |
| `tests/` | Automated checks for login, tokens, permissions, products, and health. |
| `compose.yaml` | Starts the API, PostgreSQL, and Redis containers together. |
| `Dockerfile` | Instructions for building the API container. |
| `.env.example` | Example local settings; copy it to `.env`. |
| `.github/workflows/tests.yml` | Runs tests and lint checks when code is pushed. |
| `docs/learning-guide.md` | Step-by-step feature plan and concept explanations. |
| `docs/architecture.md` | Current system shape, data model, API, and limitations. |

### How one request travels through the code

For example, when a customer asks for their profile:

1. `app/main.py` has connected the `/users/me` route.
2. `app/api/routes/users.py` handles the request.
3. `app/api/dependencies.py` checks the access token and loads the user.
4. `app/db.py` provides a database session to read that user.
5. `app/schemas.py` shapes the safe profile response; password data is not sent.

This separation makes each part easier to understand, test, and change.

## Run tests on your computer

The Docker setup is best for running the full app. To run the tests and lint
checks directly on your computer, use Python 3.12+:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

The tests use a temporary in-memory SQLite database, so they do not need
PostgreSQL or Redis. To run the API without Docker, install the same
dependencies, apply migrations, and start the server:

```bash
DATABASE_URL=sqlite+pysqlite:///./shopsphere.db alembic upgrade head
DATABASE_URL=sqlite+pysqlite:///./shopsphere.db uvicorn app.main:app --reload
```

## What to build next

Follow the numbered sequence in [`docs/learning-guide.md`](docs/learning-guide.md):
Redis caching, carts and safe inventory reservation, orders and idempotent
checkout, payments and webhooks, background jobs, security protections,
observability, and production deployment. Each milestone says what it adds
and which system-design idea it teaches.

See [`docs/architecture.md`](docs/architecture.md) for the current technical
details and known limitations.

For a beginner-friendly explanation of every current feature, the concept
behind it, and what each idea teaches, read
[`docs/FEATURES_AND_CONCEPTS.md`](docs/FEATURES_AND_CONCEPTS.md).

For a complete step-by-step setup, manual feature tests, automated test
instructions, and a beginner-to-advanced system-design glossary, read
[`docs/SETUP_AND_SYSTEM_DESIGN_GUIDE.md`](docs/SETUP_AND_SYSTEM_DESIGN_GUIDE.md).
