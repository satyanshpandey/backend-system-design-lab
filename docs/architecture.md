# Architecture and API notes

## Current shape

```text
Client
  |
  v
FastAPI routers (/api/v1)
  |-- authentication and user dependencies
  |-- catalog routes
  |-- health routes
  v
SQLAlchemy session -> PostgreSQL
```

The API is a modular monolith. PostgreSQL owns user, session, and catalog
state. Redis is present in Compose for the next caching/coordination milestones
but is not yet a runtime dependency. No queue, payment provider, or
microservice boundary is implemented at this stage.

## Current data model

- `users`: normalized unique email, Argon2 password hash, role, active flag.
- `refresh_sessions`: user, one-way token hash, expiry and revocation times.
- `products`: unique SKU, integer-cent price, nonnegative stock, active flag,
  version for optimistic writes.

The migration in `migrations/versions/0001_initial_schema.py` is the schema
source of truth. Models and migrations should evolve together.

## Current request flows

### Login and refresh

1. Login verifies the password hash and account status.
2. The API returns a short-lived access JWT and a random refresh token.
3. The database stores only the refresh token hash.
4. Refresh conditionally revokes the old session and inserts a replacement in
   one transaction.
5. Replaying a rotated token returns 401.

JWT access tokens are intentionally not revoked on logout in this first
iteration. Their 15-minute maximum lifetime bounds the window. A future
denylist or per-user token version would trade extra server state for faster
revocation.

### Product update

1. Authentication resolves the active user from the verified JWT subject.
2. The role dependency rejects non-admin writes.
3. The client includes the product version it last read.
4. The update writes only if the stored version still matches, then increments
   it. A mismatch returns 409 and makes the client reload.

## Endpoint contract

All application endpoints use `/api/v1`. Health endpoints are unversioned for
container orchestration.

| Method | Path | Access |
| --- | --- | --- |
| GET | `/health/live` | Public |
| GET | `/health/ready` | Public; checks database |
| POST | `/api/v1/auth/register` | Public |
| POST | `/api/v1/auth/login` | Public |
| POST | `/api/v1/auth/refresh` | Refresh token required |
| POST | `/api/v1/auth/logout` | Refresh token required |
| GET | `/api/v1/users/me` | Access token required |
| GET | `/api/v1/products` | Public |
| GET | `/api/v1/products/{id}` | Public |
| POST | `/api/v1/products` | Admin access token |
| PATCH | `/api/v1/products/{id}` | Admin access token |

## Important current limitations

- Registration is not email-verified yet.
- Refresh tokens are returned in JSON; browser cookie/CSRF policy is not yet
  implemented.
- Refresh session listing, device revocation, and password reset are pending.
- Product search uses a simple `ILIKE` query and offset pagination.
- Product cache, category/variant/review tables, carts, orders, stock
  reservations, payments, broker, and worker are not implemented.
- SQLite is for local unit tests only; PostgreSQL integration and concurrency
  behavior must be validated against PostgreSQL before production.
- Rate limiting, CORS allowlists, security headers, tracing, metrics, and
  production secrets management remain to be added.

These are intentional milestones, not hidden capabilities. See
[`learning-guide.md`](learning-guide.md) for what to implement next and why.
