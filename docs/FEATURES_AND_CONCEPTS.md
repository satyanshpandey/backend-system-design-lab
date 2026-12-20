# ShopSphere features and concepts, explained simply

This guide is for readers who are new to backend development and system
design. It explains what ShopSphere can do **today**, what ideas those features
teach, and what is only planned for later.

> **Important:** ShopSphere is a learning project, not a finished online shop.
> The features marked **Working now** are in the code and have tests. Features
> marked **Planned** are ideas for future milestones; they do not work yet.

## What is ShopSphere?

ShopSphere is the server side of a pretend online shop. A website or phone app
can send it requests such as “log this person in” or “show me the products.”
The backend checks the request, applies rules, reads or changes the database,
and sends a response.

It currently runs as a **modular monolith**: one application, organized into
separate areas such as authentication and products. That keeps the first
version easier to run and understand. We can consider splitting it into
multiple services later if there is a real reason.

## Feature status at a glance

| Feature | Status | What you can learn |
| --- | --- | --- |
| Start the API and check its health | Working now | How an API runs and how health checks help deployments |
| Create accounts and log in | Working now | Password hashing, input validation, and authentication |
| Access and refresh tokens | Working now | JWTs, token expiration, stored sessions, and revocation |
| Customer and admin permissions | Working now | Authorization and role-based access control |
| Browse and search products | Working now | REST endpoints, filtering, indexes, and pagination |
| Admin product updates | Working now | Data validation and optimistic concurrency |
| Database schema changes | Working now | Relational tables and repeatable migrations |
| Run API, PostgreSQL, Redis with Docker Compose | Working now | Containers and local service setup |
| Automated tests and CI checks | Working now | How to catch mistakes automatically |
| Redis caching and rate limiting | Planned | Faster reads and fair-use limits across servers |
| Cart, stock reservation, and checkout | Planned | Transactions, concurrency, and preventing overselling |
| Orders, payments, and webhooks | Planned | State machines, retries, and duplicate-safe processing |
| Background workers and notifications | Planned | Queues and work that should happen outside a web request |
| Metrics, logs, traces, and deployment scaling | Planned | Finding problems and planning for more traffic |

## Working features: what happens and what you learn

### 1. Starting the API and checking its health

**What works:** Docker Compose starts the FastAPI application, PostgreSQL, and
Redis. The API has two check endpoints:

- `GET /health/live` answers “Is the application process running?”
- `GET /health/ready` answers “Can the application reach the database?”

**Concept — API:** An API is a set of agreed request and response rules that
lets one program talk to another. Here, a client sends HTTP requests and
ShopSphere returns JSON.

**Concept — health check:** A health check is a small test used by a person or
deployment tool to decide whether an application is alive and ready. “Alive”
and “ready” are different: the process might run while its database is down.

**What you learn:** How an application depends on other services and why
deployments should not send users to an instance before it is ready.

**Try it:** Open <http://localhost:8000/health/live> and
<http://localhost:8000/health/ready> after starting the project.

### 2. Creating an account and storing passwords safely

**What works:** A customer can register with an email and a password of at
least 12 characters. The database stores a password hash, not the original
password.

**Concept — hashing:** Hashing turns a value into a one-way result. A secure
password hash is deliberately expensive to calculate. When a person logs in,
the server checks their password against the stored hash. It does not need to
recover the original password.

**Concept — validation:** Validation checks that received data follows the
rules before the application uses it. ShopSphere checks the email format,
password length, and field limits.

**What you learn:** Never store readable passwords; validate user input at the
edge of the application; and return safe user information rather than
password-related data.

**Where:** `app/api/routes/auth.py`, `app/core/security.py`, and
`app/schemas.py`.

### 3. Logging in with access and refresh tokens

**What works:** Login returns two credentials:

- An **access token**, which is short-lived and sent with protected requests.
- A **refresh token**, which can be exchanged for a new token pair.

The refresh token is random and opaque: it does not contain user details. The
database stores only its hash. Refreshing replaces the old token, and trying to
reuse an old token is rejected. Logging out revokes the refresh session.

**Concept — authentication:** Authentication answers “Who are you?” The login
endpoint checks a password and establishes the caller's identity.

**Concept — authorization:** Authorization answers “What are you allowed to
do?” ShopSphere checks the user's role before allowing admin product changes.

**Concept — JWT:** A JSON Web Token is a signed string that carries claims,
such as the user's ID and when the token expires. The signature lets the
server detect tampering. A JWT is not encrypted by default; do not put secrets
inside it.

**Concept — token expiration:** Credentials should not remain valid forever.
Short-lived access tokens limit how long a stolen token can be used. The
refresh token can obtain a replacement access token while its session remains
valid.

**Concept — token rotation and revocation:** Rotation means replacing a
credential when it is used. Revocation means marking a credential as no longer
valid before its normal expiry. ShopSphere rotates refresh tokens and stores
their session state so it can revoke them.

**What you learn:** How identity and permissions differ, why token expiry
matters, and how to prevent the same refresh token from being used repeatedly.
Access tokens remain usable until their short expiry after logout; that is a
deliberate tradeoff in this first version.

**Try it:** Use `POST /api/v1/auth/register`, then
`POST /api/v1/auth/login`. Send the returned access token as
`Authorization: Bearer <token>` to `GET /api/v1/users/me`.

**Where:** `app/api/routes/auth.py`, `app/api/routes/users.py`,
`app/api/dependencies.py`, and `app/core/security.py`.

### 4. Customer and admin roles

**What works:** New public signups become customers. Only an admin can create
or update products. A normal customer attempting those operations gets an
“insufficient role” response.

**Concept — role-based access control (RBAC):** RBAC groups permissions by
role. For example, a customer may browse products while an admin may edit
them. The server must check permissions; hiding a button in a website is not
security.

An admin is created through a protected terminal command, not by sending
`"role": "admin"` to the public registration endpoint:

```bash
docker compose exec api python -m app.cli create-admin admin@example.com
```

**What you learn:** Permission checks belong on the backend, and a public user
must not be allowed to grant themselves extra privileges.

**Where:** `app/api/dependencies.py`, `app/api/routes/products.py`, and
`app/cli.py`.

### 5. Browsing, searching, and paging through products

**What works:** Anyone can list active products, search product names, and
read an individual product. List results have a bounded page size:

```text
GET /api/v1/products?limit=20&offset=0&q=keyboard
```

**Concept — pagination:** Pagination divides a long list into smaller pieces.
`limit` says how many results to return, and `offset` says how many to skip.
This keeps a request from returning an unbounded number of rows.

**Concept — database index:** An index is like the index at the back of a
book. It helps the database find rows without scanning every row. Indexes can
make reads faster, but take extra space and can make writes a little slower.

**What you learn:** How to shape list endpoints, why large responses should be
limited, and why database indexes should support real query patterns.

**What is not here yet:** Full-text search, category filters, product images,
brands, product variants, reviews, and cursor pagination.

**Where:** `app/api/routes/products.py` and `app/models.py`.

### 6. Updating products without silently losing someone else's change

**What works:** Every product has a `version`. An admin sends the version they
last saw when making an update. If another update happened first, the server
rejects the stale edit with HTTP 409 instead of silently overwriting the newer
data.

**Concept — optimistic concurrency:** This approach assumes two people usually
will not edit the same record at exactly the same time. It checks at save time
whether the record changed. If it did, the caller reloads and tries again.

This differs from **pessimistic locking**, where the database locks a record
while one operation is working on it.

**What you learn:** Concurrent updates can happen even when there is only one
application; the database needs a clear rule for handling conflicting edits.

**Where:** `app/api/routes/products.py` and `app/models.py`. A test checks both
a successful update and a stale update.

### 7. Database tables and migrations

**What works:** SQLAlchemy models describe users, refresh sessions, and
products. Alembic records how the database should be created or changed.

**Concept — relational database:** A relational database stores information
in tables made of rows and columns. Tables can link to one another; for
example, a refresh session belongs to a user.

**Concept — migration:** A migration is a saved instruction for changing a
database structure over time. Rather than manually creating tables on each
computer, everyone can apply the same migration in order.

**Concept — database constraint:** A constraint is a rule enforced by the
database itself. ShopSphere uses unique email/SKU values and prevents negative
prices and stock. This protects important rules even if a request bypasses
application validation.

**What you learn:** Models describe how code works with data; migrations keep
the database structure reproducible; database constraints are a final guard
for important rules.

**Where:** `app/models.py`, `app/db.py`, and `migrations/`.

### 8. Tests and automatic checks

**What works:** Tests cover registration, duplicate accounts, login, protected
profile access, refresh-token rotation and logout, health endpoints, and
admin-only product writes. GitHub Actions runs tests and lint checks when
changes are pushed.

**Concept — automated test:** A test runs code with known inputs and checks
that the result is correct. Tests let developers change code with more
confidence and catch regressions early.

**Concept — CI:** Continuous integration (CI) automatically runs checks when
code is changed. In this repository it runs the test suite and Ruff, a Python
lint tool that catches common style and code issues.

**What you learn:** Test behavior at important boundaries and let a computer
repeat checks consistently. Current tests use in-memory SQLite, so they do
not yet prove PostgreSQL-specific locking behavior.

**Where:** `tests/` and `.github/workflows/tests.yml`.

## Planned features: ideas for future lessons

These are not implemented yet. They are listed to show how the project can
grow, and what each next feature would teach.

| Planned feature | Simple explanation | Concepts it can teach |
| --- | --- | --- |
| Redis catalog cache | Keep commonly requested product data in fast memory for a short time | Cache-aside, expiry, invalidation, stale data, cache stampede |
| Rate limiting | Limit how many requests a person can make in a period | Token bucket, sliding window, distributed counters, abuse prevention |
| Shopping cart | Remember what a customer wants to buy | Data modeling, guest-to-user merge, validation, idempotent commands |
| Inventory reservation | Temporarily hold stock while a customer checks out | Transactions, concurrency, atomic updates, expiration, overselling |
| Orders and checkout | Turn a cart into a saved purchase | State machines, transaction boundaries, idempotency, compensation |
| Coupons and refunds | Apply discounts and return money | Business rules, auditability, partial refunds, valid state changes |
| Payment provider and webhooks | Connect to a payment sandbox and receive payment updates | Signatures, retries, duplicate delivery, reconciliation, circuit breakers |
| Background workers | Let slow work happen outside the API request | Queues, producer/consumer, retries, dead-letter queues, backpressure |
| Email and notifications | Notify users about accounts and orders | Event-driven work, templates, delivery failure, user preferences |
| Logs, metrics, and traces | See what the application is doing and where it is slow | Observability, request IDs, RED/USE metrics, SLOs, alerting |
| Production deployment | Run the application reliably for real users | Containers, replicas, secrets, safe migrations, backups, RPO/RTO |

### Some planned concepts, in plain language

- **Cache:** A temporary, faster copy of data. It can speed up repeated reads,
  but the application must decide how old data may be and how to update the
  copy when the original changes.
- **Rate limit:** A rule that restricts how often a client can call an
  endpoint. It helps protect the system from accidental overload and abuse.
- **Transaction:** A group of database changes treated as one unit. Either all
  succeed, or none do. This matters when an order and stock change must agree.
- **Idempotency:** A property where repeating the same request has the same
  effect as doing it once. It is important when a client times out and retries
  a payment or checkout request.
- **Message queue:** A waiting area for work. The API can put a task in the
  queue and respond quickly; a separate worker handles it later.
- **Webhook:** An HTTP message sent by another system to report an event, such
  as a payment completing. Webhooks can arrive more than once, so handling
  them safely requires signature checks and duplicate detection.
- **Retry with backoff:** Trying a failed operation again after waiting longer
  between attempts. This can help with temporary outages without hammering a
  failing service.
- **Observability:** The logs, measurements, and traces that help people
  understand what a running system is doing and why a request failed.
- **SLO:** A service-level objective is a measurable target for reliability or
  speed, such as “99.9% of requests succeed each month.”

See [`learning-guide.md`](learning-guide.md) for the detailed build order and
design tradeoffs, and [`architecture.md`](architecture.md) for the current
system shape and known limitations.

## Beginner learning path

1. Start the project using the main README.
2. Open `/docs` and try registration and login.
3. Read the matching route in `app/api/routes/auth.py`.
4. Follow the helper functions into `app/core/security.py`.
5. Try `/users/me` with and without a token.
6. Create an admin and compare what a customer and admin can do.
7. Change a product twice using the same version; observe the stale update
   being rejected.
8. Read the related tests and then the migration that creates the tables.
9. Choose the next **Planned** feature and implement it with a focused test.

The goal is not to add every technology at once. Add a tool when a feature
needs it, test the behavior, and be able to explain why it is there.
