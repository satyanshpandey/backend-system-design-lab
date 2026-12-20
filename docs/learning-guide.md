# ShopSphere learning guide

ShopSphere is a single application with clearly separated feature modules. It
starts as a modular monolith so the domain rules and database transactions are
easy to understand. Scaling and distributed-system patterns are introduced
only when a feature needs them.

## Status key

- **Implemented**: working code and focused tests exist in this repository.
- **Next**: the next coherent implementation milestone.
- **Planned**: documented target; not implemented yet.

## Build sequence

| Step | Feature | Status | Main concepts |
| --- | --- | --- | --- |
| 1 | API foundation, configuration, migrations, containers, health checks | Implemented | Modular monolith, dependency injection, REST, environment config, migrations, readiness |
| 2 | Password authentication, access JWT, refresh rotation, logout, `/users/me` | Implemented | Password hashing, bearer auth, token expiry, persistent sessions, revocation, rotation |
| 3 | Product catalog and admin writes | Implemented | Validation, roles, pagination, indexes, optimistic concurrency |
| 4 | Catalog caching and rate limits | Planned | Redis, cache-aside, invalidation, stampede prevention, token bucket |
| 5 | Cart and inventory reservation | Planned | ACID transactions, conditional updates, reservations, TTL cleanup, oversell prevention |
| 6 | Orders, coupons, and checkout | Planned | State machines, idempotency keys, transaction boundaries, outbox, saga |
| 7 | Payment provider and webhooks | Planned | HMAC verification, deduplication, retries, circuit breaker, reconciliation |
| 8 | Background jobs and domain events | Planned | Queue workers, at-least-once delivery, dead letters, backpressure, consumer idempotency |
| 9 | Security and abuse protection | Planned | Rate limiting, audit events, secret handling, OWASP API risks, least privilege |
| 10 | Metrics, logs, traces, and alerts | Planned | RED/USE metrics, correlation IDs, OpenTelemetry, SLOs, alerting |
| 11 | Test strategy and failure/load testing | Partial | Unit/integration tests exist; contract, concurrency, load, and failure tests remain |
| 12 | Production deployment and scaling exercises | Planned | Stateless replicas, Kubernetes, compatible migrations, read replicas, RPO/RTO |
| 13 | Interview diagrams and operational docs | Planned | ADRs, ERD, sequence diagrams, threat model, runbooks, tradeoff analysis |

## Step 1: Foundation — implemented

**What it does:** Runs a versioned FastAPI application against PostgreSQL (or
SQLite for tests), separates route handlers from models/configuration, and
manages schema changes with Alembic.

**Concepts applied**

- **Modular monolith:** one deployable application, with route modules by
  capability. This avoids premature network boundaries while keeping future
  extraction possible.
- **Dependency injection:** `get_db` provides a request-scoped SQLAlchemy
  session; auth dependencies can be tested independently.
- **Migrations:** Alembic upgrades the schema deterministically. Application
  startup does not create tables implicitly.
- **Liveness vs readiness:** `/health/live` means the process responds;
  `/health/ready` checks the database needed to serve traffic.
- **Configuration:** environment variables configure runtime behavior. The
  included JWT secret is development-only.

## Step 2: Authentication — implemented

Endpoints:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/users/me`

**Concepts applied**

- **Password hashing:** `pwdlib` with Argon2 hashes passwords; plaintext is
  never stored. Passwords must be at least 12 characters. Unknown-email logins
  also verify against a dummy Argon2 hash to reduce account-enumeration timing
  differences.
- **Access JWT:** short-lived signed token carries user ID, role, issue time,
  expiry, and token type. Protected routes verify the signature and then load
  the active user from PostgreSQL.
- **Refresh session:** refresh tokens are random opaque values. Only their
  SHA-256 hashes are persisted, with expiry and revocation timestamps.
- **Rotation:** refresh atomically revokes the presented session and creates a
  replacement in the same database transaction. Reuse is rejected.
- **Logout:** revokes the refresh session. Existing access tokens remain usable
  until their short expiry; that is the explicit stateless-token tradeoff.
- **RBAC:** product writes require the `admin` role. New signups are always
  `customer`; users cannot promote themselves through the public API.

For browser clients, storing refresh credentials in secure, `HttpOnly`,
`SameSite` cookies is generally preferable to JavaScript-readable storage.
This starter returns tokens as JSON for straightforward API learning; cookie
and CSRF design is a future security exercise.

**Still planned for the auth feature:** email verification, password reset,
Google/OAuth login, active-session/device listing and revocation, account
lockout, security audit events, and explicit permissions beyond the current
customer/admin roles. These teach email token expiry, OAuth authorization-code
flow, session revocation, brute-force defense, and least privilege.

Create or promote an admin after starting the database:

```bash
docker compose exec api python -m app.cli create-admin admin@example.com
```

## Step 3: Catalog — implemented

Endpoints:

- `GET /api/v1/products?limit=20&offset=0&q=keyboard`
- `GET /api/v1/products/{product_id}`
- `POST /api/v1/products` (admin only)
- `PATCH /api/v1/products/{product_id}` (admin only)

**Concepts applied**

- **Validation:** API schemas constrain lengths, quantities, and non-negative
  prices before data reaches the database.
- **Money representation:** prices are integer cents, avoiding floating-point
  rounding errors.
- **Pagination:** offset pagination has a bounded limit. Cursor pagination is
  a planned exercise for large/changing datasets.
- **Indexes and constraints:** unique SKU/email, query indexes, and database
  checks protect important invariants even if application validation is
  bypassed.
- **Optimistic concurrency:** each product has a `version`. An update must
  include the version it read; a stale version gets HTTP 409 instead of silently
  overwriting newer data.

**Still planned for the catalog:** categories, brands, variants, image metadata
stored in object storage, reviews, coupon/featured-product administration,
soft deletion, full-text search, and cursor pagination. These will introduce
normalized relationships, search indexes, external asset storage, moderation,
and read-query tradeoffs.

## Step 4: Cache and rate limiting — planned

Add Redis only when catalog read load provides a reason to cache. Use
cache-aside: check Redis, query PostgreSQL on a miss, cache the result briefly.
Invalidate product detail/list keys after committed writes. Add TTL jitter and
single-flight refresh to reduce cache stampedes. On cache outage, decide and
test whether catalog reads fail open to PostgreSQL or fail closed; do not make
that tradeoff accidentally.

Rate limiting will use Redis atomic counters (token bucket or sliding window)
with separate policies for login, public catalog traffic, and authenticated
users. This teaches distributed counters: per-process memory limits do not
coordinate across API replicas.

Planned cache targets are product detail, category listings, and featured
products. Versioned keys, TTL jitter, invalidation after commit, and cache-hit
metrics make stale-data behavior visible and testable.

## Step 5: Cart and inventory reservation — planned

Model guest and user carts separately, then merge on login. Checkout must not
oversell. Use a short database transaction and an atomic conditional stock
update (for example, decrement only when `stock_count >= requested_quantity`)
or a reservation table with expiry. A cleanup worker releases expired
reservations. Add inventory adjustments, low-stock alerts, and idempotent cart
commands as follow-on exercises.

Test two independent database sessions trying to reserve the last unit. A
distributed Redis lock alone is not the source of truth: PostgreSQL constraints
and conditional writes must protect inventory even if Redis is unavailable.
Guest-cart merging teaches conflict resolution; expiring reservations teach
TTL-based cleanup and recovery after an abandoned checkout.

## Step 6: Orders and checkout — planned

Create immutable order-item snapshots so later catalog changes do not rewrite
the purchase record. Define allowed status transitions and perform order,
reservation, and idempotency-record updates within a transaction.

Use an idempotency key scoped to the customer and operation. Persist the key
and response/result so a retry after a network timeout returns the original
order instead of charging or reserving twice. For workflows that span services,
use a saga and compensating actions; keep a modular-monolith checkout in a
single transaction where possible. Add coupon validation, tax/discount
calculation, cancellation, order history, admin fulfillment, immutable
invoices, and full/partial refunds. Explicit state transitions prevent invalid
operations such as fulfilling an unpaid order.

## Step 7: Payments — planned

Place payment-provider calls behind an adapter. Webhooks must verify the
provider signature over the raw request body, persist the provider event ID,
and process duplicates idempotently. Retry transient errors with exponential
backoff and jitter; send exhausted messages to a dead-letter queue. Reconcile
local payment records against provider records rather than assuming delivery
is perfect. Use a sandbox provider for payment intents, authorization/capture,
refunds, and reconciliation reports. A circuit breaker limits the blast radius
of a failing external provider.

Never put real payment credentials in the repository. Development and tests
should use a sandbox or fake provider.

## Step 8: Workers and messaging — planned

Use a broker for email, invoice generation, and other work that should not
extend an API request. Start with one event producer and one idempotent
consumer. Add retry limits, dead-letter handling, message schema versions,
queue-lag metrics, and graceful shutdown. The outbox pattern will ensure a
database commit and its event publication cannot silently diverge. Events will
drive email verification, password-reset messages, order confirmations,
in-app notifications, optional SMS, invoice generation, search re-indexing,
and scheduled cleanup. Define event names such as `user.registered`,
`order.created`, `payment.completed`, and `inventory.low`.

## Step 9: Security — partly implemented, more planned

Already present: password hashing, input constraints, token expiry, hashed
refresh credentials, account-active checks, and admin-only catalog writes.

Planned: login throttling, email verification, password reset, session/device
management, OAuth, API keys, security audit log, secure cookie/CSRF flow,
secret rotation, upload validation, request-size limits, secure headers,
suspicious-login detection, and an OWASP API threat-model exercise. API keys
will be scoped to an integration and stored as one-way hashes, separate from
human-user login. Production deployment must set a unique secret of at least
32 characters and use TLS.

## Step 10: Observability — planned

Add JSON logs with request IDs, OpenTelemetry traces across API/database/queue,
and Prometheus metrics for request rate, error rate, latency, saturation,
queue lag, cache hits, and checkout success. Define an SLO before making
alerts. Avoid high-cardinality labels such as raw user IDs. Add dependency
health details, payment success/failure rates, inventory conflicts, worker
failure counts, and alert runbooks so an operator can trace a checkout across
the whole workflow.

## Step 11: Testing — initial coverage implemented

Current tests cover registration, duplicate/weak credentials, login, protected
profile access, refresh rotation, logout, basic health, and admin-only product
writes. The in-memory SQLite database keeps the first test loop lightweight.

Planned tests: real-PostgreSQL integration via Testcontainers, migration
compatibility, concurrent inventory reservations, duplicate webhook delivery,
queue retries, contract tests, property-based tests, load/soak testing, and
failure injection. Add fixtures/factories, auth permission matrices, rate-limit
behavior, cache invalidation, idempotency, and payment-provider contract tests.
SQLite tests do not prove PostgreSQL locking behavior.

## Step 12–13: Deployment and interview practice — planned

After feature behavior is tested, add CI, production container hardening,
Kubernetes deployment, secrets/config management, compatible rolling
migrations, autoscaling, backups/restore, read replicas, and failure drills.
Store product images in object storage and serve them through a CDN. Keep API
and workers independently scalable; evaluate database partitioning only after
measuring actual limits. Document RPO/RTO and scaling limits. Add an ER
diagram, component and sequence diagrams, ADRs, threat model, load-test report,
and runbooks.

## Learning order and interview prompts

1. Follow one request from FastAPI routing through dependency injection,
   validation, SQLAlchemy, and response serialization.
2. Explain why access and refresh tokens have different lifetimes and storage.
3. Demonstrate a refresh-token replay and explain why it is rejected.
4. Make a stale product edit and explain the HTTP 409 optimistic-lock response.
5. Later, race two checkouts for one item and prove inventory cannot go below
   zero.
6. Break Redis or the broker and explain the chosen availability/consistency
   behavior using metrics and traces.
7. Estimate the next bottleneck before proposing a cache, replica, queue, or
   service split.
