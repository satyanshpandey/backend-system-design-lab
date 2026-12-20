# ShopSphere: setup, testing, and system design from the beginning

This is the hands-on companion to the project README. It is written for someone
who may be new to backend development and system design.

It explains, in order:

1. What you need to install.
2. How to download and start the project.
3. How to try every feature that is implemented today.
4. How to run the automated tests.
5. What the current code teaches.
6. Important system-design concepts, from beginner to advanced.
7. Which concepts are lessons for later, not features that work today.

> **Be honest about the status:** this codebase is a learning starter, not a
> complete shop. The “Working today” section describes real endpoints and code.
> Redis is started by Docker Compose but the API does not use it yet. Carts,
> orders, payments, queues, caching, rate limiting, metrics, and production
> scaling are future learning projects.

## 1. What are we building?

ShopSphere is the backend for a pretend online store. A browser, phone app, or
command-line tool sends a request. The backend checks that request, applies
business rules, reads or changes a database, and sends back a response.

For example:

```text
Browser asks to sign in
    -> FastAPI receives the HTTP request
    -> ShopSphere checks the password
    -> PostgreSQL stores the user's refresh session
    -> ShopSphere returns tokens as JSON
```

The project is a **modular monolith**. That means it runs as one application
but organizes related code into modules such as authentication and products.
This is usually easier to learn and operate than starting with many separate
services. Later sections explain how to decide when a system needs more.

## 2. What is working right now?

| Feature | What you can do | What it teaches |
| --- | --- | --- |
| API and health checks | Start the API and check that it and its database respond | HTTP APIs, service dependencies, liveness and readiness |
| Customer accounts | Register an account; duplicate emails are rejected | Input validation, database uniqueness, password hashing |
| Login | Check a password and receive access and refresh tokens | Authentication, JWTs, expiration |
| Refresh and logout | Replace a refresh token or revoke its session | Server-side session state, token rotation, revocation |
| Protected profile | Read your profile only when you provide an access token | Bearer authentication, dependency injection |
| Product browsing | List, search, and read active products | REST, SQL queries, indexes, pagination |
| Admin product management | Admins can add and edit products | Authorization, role checks, validation |
| Stale-edit protection | Reject an edit based on an old product version | Optimistic concurrency |
| Database schema | Create tables using an Alembic migration | Relational models, constraints, schema versioning |
| Local environment | Start the API, PostgreSQL, and Redis together | Containers and repeatable local development |
| Automated checks | Run tests and lint checks locally and in GitHub Actions | Regression testing and continuous integration |

The route-to-code map, with exact file and line links, is in
[`FEATURES_AND_CONCEPTS.md`](FEATURES_AND_CONCEPTS.md). The detailed roadmap
and design reasoning are in [`learning-guide.md`](learning-guide.md).

## 3. What to install

### Recommended: Docker

Install:

- **Git**, to download the project.
- **Docker Desktop** on Windows or Mac, or **Docker Engine and Docker Compose**
  on Linux.

The Docker setup includes the API, PostgreSQL database, and Redis. You do not
need to install PostgreSQL or Redis separately.

Check that the commands are available:

```bash
git --version
docker --version
docker compose version
```

You need internet access the first time, because Docker downloads base images.

### Optional: run Python directly on your computer

For local Python tests or running the API without Docker, also install Python
3.12 or newer:

```bash
python --version
```

Some computers call Python 3 `python3`, so use `python3` instead of `python` in
the commands below if needed.

## 4. Download the project

Open Terminal on Mac/Linux, PowerShell on Windows, or a terminal in your code
editor. Run:

```bash
git clone https://github.com/satyanshpandey/backend-system-design-lab.git
cd backend-system-design-lab
```

`git clone` downloads a copy of the repository. `cd` enters the downloaded
project folder. If you already cloned it, just `cd` into that folder.

## 5. Set up and start with Docker

### Mac and Linux

From the project folder:

```bash
cp .env.example .env
docker compose up --build
```

### Windows PowerShell

From the project folder:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

### What those commands do

1. The copy command creates your own `.env` settings file from the example.
2. Docker builds the API image using `Dockerfile`.
3. Docker starts three containers described in `compose.yaml`:
   - `api`: the Python FastAPI application.
   - `db`: the PostgreSQL database.
   - `redis`: Redis, reserved for later caching and rate-limit exercises.
4. Docker waits for PostgreSQL and Redis health checks.
5. The API container runs the Alembic database migration.
6. The API starts listening on port `8000`.

Wait until startup messages say the API is listening. Keep this terminal open
while you try the project.

Open:

- Interactive API page: <http://localhost:8000/docs>
- Is the API process alive? <http://localhost:8000/health/live>
- Is the database reachable? <http://localhost:8000/health/ready>

The `/docs` page is generated from the API code. It lets you send requests
without writing commands. The examples below use `curl`, which is available
by default on Mac/Linux and in current Windows installations.

### Stopping and restarting

To stop containers, press `Ctrl+C` in the terminal running Compose. You can
also run:

```bash
docker compose down
```

This stops and removes the containers but keeps the named database volume.
Starting again with `docker compose up` keeps your database data.

**Careful:** `docker compose down --volumes` also deletes the database and
Redis volumes. That erases locally saved data. Only use it when you really
want a fresh database.

## 6. Try every feature that currently works

Run these examples while the API is running. Use `/docs` if you prefer a
visual interface. In the docs page, click **Try it out**, enter the values,
and click **Execute**.

The examples use a sample account. You can choose a different email. Passwords
must be at least 12 characters.

The multi-line `curl` examples below use Bash formatting (Mac/Linux/Git Bash).
On Windows PowerShell, the simplest option is the interactive `/docs` page.
PowerShell users who prefer commands can use `curl.exe` and replace Bash's
backslash line continuations with PowerShell backticks; in older PowerShell
versions, `curl` by itself may be an alias for a different command.

### Feature A: check application health

```bash
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```

The live response means the API process answered. The ready response means it
also reached PostgreSQL. Redis is not checked by the readiness endpoint
because the API does not currently depend on Redis.

**Try learning:** stop the database container in a second terminal:

```bash
docker compose stop db
```

Call `/health/live` and `/health/ready` again. The process should still be
alive, but the readiness request should return an error because the database
is unavailable. Restart the database afterwards:

```bash
docker compose start db
```

### Feature B: register a customer

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"student@example.com","password":"LearningPassword123!"}'
```

Expected: HTTP `201 Created`, with an ID, normalized email, role, active
status, and creation time. The password and password hash should not appear
in the response.

**What it does:** the request schema validates input, the security helper
hashes the password, and the route saves a user record. The database refuses
duplicate email addresses.

Try registering the same email again. Expected: HTTP `409 Conflict`. Try a
password shorter than 12 characters. Expected: HTTP `422 Unprocessable
Entity` from request validation.

### Feature C: log in

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"student@example.com","password":"LearningPassword123!"}'
```

Expected: HTTP `200 OK`, with `access_token`, `refresh_token`, `token_type`,
and `expires_in`. Keep the returned values for the next steps.

Use the email with different capitalization if you want to test normalization.
Try a wrong password or an email that is not registered. Both should receive
the same general unauthorized response.

**What it does:** the backend checks the password hash. It creates a short
access JWT and a random refresh credential. It stores a hash of the refresh
credential, not the credential itself.

### Feature D: visit a protected profile

Copy the `access_token` from the login response. Replace the sample text below
with the actual value:

```bash
curl http://localhost:8000/api/v1/users/me \
  -H 'Authorization: Bearer PASTE_ACCESS_TOKEN_HERE'
```

Expected: HTTP `200 OK` and your safe profile fields.

Now call it without the header:

```bash
curl -i http://localhost:8000/api/v1/users/me
```

Expected: HTTP `401 Unauthorized`. The `-i` option displays the HTTP status
and response headers as well as the response body.

**What it does:** a FastAPI dependency checks the token signature and expiry,
loads the user from the database, and refuses inactive or unknown accounts.

### Feature E: refresh a token and see token rotation

Copy the `refresh_token` returned at login:

```bash
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H 'Content-Type: application/json' \
  -d '{"refresh_token":"PASTE_REFRESH_TOKEN_HERE"}'
```

Expected: HTTP `200 OK` and a new access/refresh pair. Save the new
`refresh_token`.

Send the **old** refresh token again. Expected: HTTP `401 Unauthorized`.
The original credential was rotated and cannot be reused.

**What it does:** the old session is revoked and a new session is stored in
the same database transaction. This is server-side session state; the access
JWT itself is not stored in the database.

### Feature F: log out

Use the newest refresh token (the one returned by the refresh step):

```bash
curl -i -X POST http://localhost:8000/api/v1/auth/logout \
  -H 'Content-Type: application/json' \
  -d '{"refresh_token":"PASTE_NEW_REFRESH_TOKEN_HERE"}'
```

Expected: HTTP `204 No Content`. Try refreshing with that same token:
expected HTTP `401 Unauthorized`.

**Important current behavior:** logout revokes the refresh session. An access
token that was already issued may still work until its short expiry. This is
the documented tradeoff for stateless access tokens in this first version.

### Feature G: browse and search products

There are no sample products by default. Before adding one, an empty list is
normal.

```bash
curl 'http://localhost:8000/api/v1/products?limit=20&offset=0'
curl 'http://localhost:8000/api/v1/products?q=systems&limit=10&offset=0'
```

Expected: a JSON object with `items`, `total`, `limit`, and `offset`. Product
detail is available at `GET /api/v1/products/PRODUCT_ID` after creating a
product.

**What it does:** the route returns only active products, limits the number
of results, applies an optional name search, and sorts the results.

### Feature H: customer cannot add products

A newly registered user has the `customer` role. Log in as that customer and
copy the access token. Try to create a product:

```bash
curl -i -X POST http://localhost:8000/api/v1/products \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer PASTE_CUSTOMER_ACCESS_TOKEN_HERE' \
  -d '{"sku":"BOOK-001","name":"Systems Design","description":"Example","price_cents":2500,"stock_count":5}'
```

Expected: HTTP `403 Forbidden`. This confirms that the server checks
permissions; a user cannot get admin access by changing the request body.

### Feature I: create an admin

Open a second terminal in the project folder and run:

```bash
docker compose exec api python -m app.cli create-admin admin@example.com
```

The command asks for a password without displaying it as you type. Use a
password of at least 12 characters. The CLI creates the account or promotes
the given account to admin. The public registration endpoint never grants
admin access.

Log in using the admin email and password:

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"PASTE_ADMIN_PASSWORD_HERE"}'
```

Copy the returned admin `access_token`.

### Feature J: admin creates and reads a product

Create a product with the admin token:

```bash
curl -X POST http://localhost:8000/api/v1/products \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer PASTE_ADMIN_ACCESS_TOKEN_HERE' \
  -d '{"sku":"BOOK-001","name":"Systems Design","description":"Example product","price_cents":2500,"stock_count":5}'
```

Expected: HTTP `201 Created`. Save the returned product `id` and `version`.
`price_cents` is a whole number of cents, so `2500` represents `$25.00`.

Now list products or read a single one:

```bash
curl 'http://localhost:8000/api/v1/products?limit=20&offset=0'
curl http://localhost:8000/api/v1/products/PASTE_PRODUCT_ID_HERE
```

Try creating another product with the same SKU. Expected: HTTP `409 Conflict`.
Try a negative price or stock count. Expected: HTTP `422` from input
validation.

### Feature K: update a product and test stale-write protection

Use the product ID from the previous step. The new product starts at version
`1`:

```bash
curl -X PATCH http://localhost:8000/api/v1/products/PASTE_PRODUCT_ID_HERE \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer PASTE_ADMIN_ACCESS_TOKEN_HERE' \
  -d '{"name":"Updated Systems Design","version":1}'
```

Expected: HTTP `200 OK`, with version `2`.

Now repeat an update but still claim the version is `1`:

```bash
curl -i -X PATCH http://localhost:8000/api/v1/products/PASTE_PRODUCT_ID_HERE \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer PASTE_ADMIN_ACCESS_TOKEN_HERE' \
  -d '{"name":"Stale edit","version":1}'
```

Expected: HTTP `409 Conflict`. The server prevents your old edit from
silently replacing newer data. An update with a `null` field or no changeable
fields is rejected with HTTP `422`.

### Feature L: use the API documentation page

Open <http://localhost:8000/docs>. Expand an endpoint, click **Try it out**,
fill in the JSON, and click **Execute**. For protected endpoints, use the
**Authorize** button and enter:

```text
Bearer YOUR_ACCESS_TOKEN
```

The docs page is useful for learning, but it does not replace checking
permissions or validating requests on the server.

## 7. Run the automated tests

### Run tests with Python on your computer

You need Python 3.12+. From the project folder:

#### Mac/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

#### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

If PowerShell refuses to activate the virtual environment, you can invoke the
environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
```

The tests use a fresh, in-memory SQLite database. They do not need the Compose
database or Redis. You should see all tests pass, followed by Ruff reporting
no lint issues.

### What each test group checks

- `tests/test_auth.py`: registration, safe responses, login, protected
  profiles, refresh-token rotation, logout, duplicate accounts, and weak
  passwords.
- `tests/test_catalog.py`: health checks, pagination, customer permissions,
  admin product updates, stale versions, and invalid null updates.
- `tests/conftest.py`: gives each test a clean database and common test client.

GitHub Actions runs the same test and lint checks after pushes and pull
requests. The automated test database uses SQLite, so PostgreSQL-specific
locking and concurrency must be tested separately in a future milestone.

## 8. Run the API without Docker (optional)

This is useful for learning Python and editing the application. You still
need Python 3.12+. The following starts the API with a local SQLite database
instead of PostgreSQL.

After setting up the Python virtual environment and installing dependencies
using the steps above:

#### Mac/Linux

```bash
export DATABASE_URL='sqlite+pysqlite:///./shopsphere.db'
alembic upgrade head
uvicorn app.main:app --reload
```

#### Windows PowerShell

```powershell
$env:DATABASE_URL = "sqlite+pysqlite:///./shopsphere.db"
alembic upgrade head
uvicorn app.main:app --reload
```

The `--reload` option restarts the server when you edit a Python file. Keep
the environment variable set in the same terminal where you run the API.
This command runs only the API; it does not start Redis.

## 9. Troubleshooting

### “Port 8000 is already allocated”

Another application is using port `8000`. Stop that application, or edit the
API port in `compose.yaml`, for example from `"8000:8000"` to `"8001:8000"`.
Then open `http://localhost:8001/docs`.

### “The .env file is missing”

Create it from the example file:

```bash
cp .env.example .env
```

On PowerShell, use:

```powershell
Copy-Item .env.example .env
```

### The API is still starting or says the database is unavailable

Check container status and logs:

```bash
docker compose ps
docker compose logs api
docker compose logs db
```

PostgreSQL may need a little time on first startup. Wait, then refresh the
readiness page.

### I changed code but do not see the change

For Python code under Docker, rebuild and restart:

```bash
docker compose up --build
```

For local `uvicorn --reload`, save the file and watch the server terminal for
reload errors.

### I want a clean local database

This removes containers **and local database data**:

```bash
docker compose down --volumes
docker compose up --build
```

Do not use the volume-removal command if you need to keep your local data.

## 10. System design: what does that mean?

**System design** is planning how parts of a software system fit together so
the system can meet its needs. It includes the code, databases, network,
security, operations, and how the design changes as usage grows.

System design is not “add every popular technology.” It is:

1. Understand what users need.
2. Estimate the amount and type of work.
3. Choose the simplest design that can meet those needs.
4. Identify what can fail and how the system should respond.
5. Measure the running system.
6. Change the design when evidence shows it is needed.

An interview answer should explain **why** a component is needed, what
alternatives exist, and what tradeoff the choice introduces.

### Feature-status labels in this guide

- **Working in this code:** implemented and callable in this repository.
- **Demonstrated in this code:** a small working example of a larger concept.
- **Planned lesson:** explained here, but needs future implementation before
  it works in ShopSphere.
- **Production decision:** depends on the real product and its requirements;
  there is no one universally correct choice.

## 11. System-design concepts from beginner to advanced

### A. Requirements and how to reason about a design

#### Functional requirements

These are things the system must do. “Customers can register,” “admins can
add products,” and “the system can process a refund” are examples.

**In ShopSphere:** registration and product operations are working. Refunds
are planned.

#### Non-functional requirements

These describe how well or under what conditions the system should work.
Examples include speed, availability, security, accessibility, and cost.

**What to learn:** Ask for measurable targets. “Fast” is vague; “95% of
catalog requests finish in under 200 milliseconds” is something you can test.

#### Constraints and assumptions

A constraint is a limit you must work within, such as a deadline, budget,
technology, region, or existing database. An assumption is something you
believe but have not yet confirmed.

**Interview habit:** state assumptions clearly before designing. Do not invent
large-scale traffic when the problem never said it exists.

#### Back-of-the-envelope estimation

A rough calculation used to understand the scale of a system. Estimate users,
requests per second, stored data, and network traffic. The estimate need not
be exact; it helps expose likely bottlenecks.

**Example questions:** Is this mostly reading or writing? Are there 100
requests a minute or 100,000 a second? How much data is kept, and for how
long?

#### Bottleneck

The part currently limiting overall performance or throughput. It might be
the database, an external API, CPU, network, or a slow query.

**Lesson:** measure first; improve the bottleneck shown by evidence instead
of adding technology by guesswork.

### B. Web/API and application basics

#### Client and server

The **client** is the program asking for something (such as a website). The
**server** receives the request, performs work, and replies. The ShopSphere
FastAPI service is the server.

#### HTTP request and response

HTTP is a common protocol for communication on the web. A request has a
method, address, headers, and sometimes a body. The response has a status code,
headers, and often a body.

Common methods:

- `GET`: read something.
- `POST`: create something or ask the server to perform an operation.
- `PUT`: replace a resource.
- `PATCH`: update part of a resource.
- `DELETE`: remove or deactivate a resource.

Common status codes in this project:

- `200`: request succeeded.
- `201`: a record was created.
- `204`: succeeded with no response body.
- `401`: caller is not authenticated.
- `403`: caller is signed in but lacks permission.
- `404`: requested item was not found.
- `409`: request conflicts with current state, such as a duplicate SKU or stale
  product edit.
- `422`: request data did not pass validation.
- `500`: unexpected server error.
- `503`: a required dependency is unavailable.

#### REST API

REST is a style for building HTTP APIs around resources and predictable
methods. ShopSphere exposes resources such as `/products` and `/users/me`.
REST is a useful convention, not a rule that fits every system.

#### API contract

The documented shape of requests and responses, including fields, status
codes, and errors. The generated OpenAPI page at `/docs` is the current
interactive API reference.

**Why it matters:** clients and servers can be built separately if they agree
on the contract.

#### Input validation and output shaping — demonstrated in this code

Validation checks incoming values before using them. Output shaping decides
which fields the API returns. ShopSphere uses Pydantic schemas in
`app/schemas.py`; for example, the password hash is not part of the user
response.

#### Dependency injection — demonstrated in this code

Dependency injection means passing a component the helpers it needs rather
than making it construct them everywhere. FastAPI's `Depends` provides
database sessions and authenticated users to route functions.

**Why it helps:** the code is easier to test and shared behavior, such as
authentication, can be kept in one place.

#### Modular monolith — used in this code

One application deployment with clear internal modules. ShopSphere has
separate routers and code for authentication, products, health, and shared
database/security helpers.

**Benefit:** fewer network and deployment problems than starting with
microservices. **Tradeoff:** modules share a process and deployment, so code
boundaries must be respected.

#### Microservices — planned concept, not used here

A system split into separately deployed services, each responsible for some
business capability. Services communicate over a network.

**Benefits:** teams can deploy or scale some parts independently.
**Costs:** network failures, distributed data consistency, service discovery,
more monitoring, more deployments, and more operational work.

**Rule of thumb:** begin with a modular monolith unless independent scaling,
ownership, or isolation is a demonstrated need.

#### API versioning — demonstrated in this code

An API version allows a service to make breaking changes without unexpectedly
breaking existing clients. ShopSphere's application routes start with
`/api/v1`.

### C. Identity, security, and permissions

#### Authentication versus authorization

- **Authentication:** “Who is making this request?”
- **Authorization:** “Is this person allowed to do this?”

Login authenticates. The admin role check authorizes product changes.

#### Password hashing — working in this code

A one-way, deliberately expensive transformation used to store passwords
safely. The server verifies a candidate password against the stored hash. It
does not decrypt a hash.

#### JWT — working in this code

A signed token containing claims such as a user ID and expiration. A signature
detects edits. JWT payloads are not secret by default; do not put passwords,
payment data, or sensitive personal information in them.

#### Access token and refresh token — working in this code

An access token is short-lived and sent with protected requests. A refresh
token lasts longer and can request a replacement pair. ShopSphere stores a
hash of each refresh token so it can expire or revoke sessions.

#### RBAC (role-based access control) — working in this code

Permissions are grouped by role, such as customer and admin. ShopSphere
requires the admin role for product writes. RBAC is simple and useful, but a
large system may need finer-grained permissions.

#### Least privilege

Give each person, program, and service only the permissions it needs to do
its job. For example, a public registration request must not be able to create
an admin.

#### CORS and CSRF

- **CORS** (Cross-Origin Resource Sharing) is a browser rule that controls
  which websites may read responses from an API. It is not a replacement for
  authentication or authorization.
- **CSRF** (Cross-Site Request Forgery) tricks a browser into sending an
  unwanted request using credentials it automatically attaches, such as
  cookies. Cookie-based authentication needs an intentional CSRF defense.

These are deployment/browser security topics to add before serving a real
browser application. The current starter does not configure a production
CORS allowlist or cookie-based login.

#### Session revocation and token rotation — demonstrated in this code

Revocation means a credential is marked unusable. Rotation means replacing a
credential when it is used. ShopSphere rotates refresh tokens and rejects the
old value.

#### OAuth and OpenID Connect — planned

OAuth is a standard for allowing one service to access resources under a
controlled permission grant. OpenID Connect builds a sign-in/identity layer
on top of OAuth. “Sign in with Google” is a common example.

These protocols avoid collecting a third-party provider's password, but
require correct redirect, state, token, and account-linking handling.

#### Rate limiting and brute-force defense — planned

Rate limiting restricts how often a client can call an endpoint. Login
throttling can slow password guessing. Production systems also consider
account lockouts carefully so attackers cannot easily lock out other users.

#### Encryption in transit and at rest — production requirement

- **In transit:** TLS/HTTPS protects data as it travels over a network.
- **At rest:** encryption protects stored disks, backups, or selected fields.

Encryption is not a replacement for authorization or good secret management.

#### Secret management — partly demonstrated, production work planned

Secrets include signing keys, passwords, and provider credentials. Keep them
out of source code and public logs. `.env.example` contains placeholders; the
local `.env` is ignored by Git. Production should use a proper secret manager,
unique values, limited access, and a rotation procedure.

#### OWASP and threat modeling — planned

OWASP publishes common application security risks and guidance. Threat
modeling is a structured way to ask what can go wrong, who might cause it, and
what controls reduce the risk. Examples include unauthorized access, unsafe
file uploads, injection, and server-side request forgery (SSRF).

### D. Data, databases, and correctness

#### Relational database — working in this code

A relational database stores structured information in tables, rows, and
columns. PostgreSQL is the normal Compose database. SQLite is used for fast
automated tests.

#### Primary key, foreign key, and unique constraint

- A **primary key** identifies one row.
- A **foreign key** links a row to a row in another table.
- A **unique constraint** prevents duplicate values.

ShopSphere uses these for users, refresh sessions, product IDs, email, and SKU.

#### Index — working in this code

An index helps a database find rows without reading the whole table. It is
similar to an index in a book. Indexes improve some reads but use storage and
add work to writes. Index columns should match real query patterns.

#### Database migration — working in this code

A recorded database structure change. Alembic applies migrations in order,
so different environments can create or upgrade their tables in a repeatable
way. Review generated migrations; they are code that can affect real data.

#### SQL and NoSQL databases

SQL databases store structured tables and support relationships and
transactions; PostgreSQL is used here. NoSQL is a broad name for databases
with other data models, including document, key-value, wide-column, and graph
databases. Each has different query and consistency strengths.

NoSQL does not automatically mean “faster” or “more scalable.” Choose a
database based on the data shape, access patterns, consistency needs, team
experience, and operational cost.

#### Database transaction and ACID

A transaction groups database operations into one unit. ACID describes
important transaction properties:

- **Atomicity:** all changes happen, or none do.
- **Consistency:** data rules remain valid.
- **Isolation:** simultaneous operations do not see invalid partial work.
- **Durability:** committed changes survive normal process restarts.

ShopSphere uses database transactions for authentication session changes and
other writes. The more complex inventory/order transaction is planned.

#### Normalization and denormalization

**Normalization** stores each fact in one suitable place and links related
data, reducing duplication. **Denormalization** intentionally copies or
precomputes data to make some reads faster, at the cost of extra update work
and a risk of copies becoming inconsistent.

Start normalized; denormalize only when measured query needs justify it.

#### Pagination — working in this code

Pagination returns a small part of a large list. ShopSphere uses offset
pagination with a maximum page size. It is straightforward, but very large
offsets can be slow and rows can shift between pages as data changes.

#### Cursor pagination — planned

Instead of saying “skip 10,000 rows,” a cursor says “continue after this
specific row.” It can be more stable and efficient for long or changing
lists, but needs a consistent sort order and a more involved API.

#### Optimistic concurrency — demonstrated in this code

An update includes the version the caller read. The database changes the row
only if that version still matches. If another writer changed it first, return
a conflict and ask the caller to reload.

#### Pessimistic locking — planned lesson

The database locks a row while an operation changes it, making other writers
wait. This can be useful for critical short operations but may lower
throughput or cause deadlocks if locks are held too long.

#### Isolation levels and deadlocks — advanced planned lessons

An isolation level controls what concurrent database transactions can see.
A deadlock occurs when operations wait on each other's locks in a cycle. The
database may cancel one transaction; the application needs a safe retry
strategy. Learn these with PostgreSQL tests, not only SQLite.

#### Read replicas — planned

A read replica copies data from a primary database and serves reads. It can
increase read capacity, but copying is not always instant. A client may write
data and then briefly not see it on a replica; this is replication lag.

#### Partitioning and sharding — advanced planned lessons

- **Partitioning** divides one database table into pieces managed by the
  database, often by date or key range.
- **Sharding** splits data across multiple database servers.

Both complicate queries, transactions, operations, and migrations. Use them
only after measuring that a simpler database design cannot meet the need.

#### Consistent hashing — advanced planned lesson

A way to map keys (such as cache entries or users) to servers so that adding
or removing a server moves relatively few keys. It is useful in some
distributed caches and sharded systems, but adds routing and rebalancing
complexity.

### E. Performance, caching, and storage

#### Latency and throughput

- **Latency:** how long one request takes.
- **Throughput:** how many requests or jobs can be completed in a period.

Tail latency describes the slow end of the experience, such as the slowest
1% of requests. A good average can hide a poor tail.

#### Cache — planned in ShopSphere

A cache keeps a temporary copy of data so repeated reads can be faster than
re-reading the main database. Redis is included in Compose, but no current API
route reads from or writes to Redis.

#### Redis

Redis is a fast in-memory data store that can be used for short-lived cached
values, counters, queues, and other data structures. It is often used for
caching and distributed rate limits. ShopSphere starts a Redis container for
future lessons, but the current API does not connect to it.

#### Cache-aside — planned

The application checks the cache first. On a miss, it reads the database,
returns the result, and saves a copy in the cache. The application is
responsible for updating or expiring that copy.

#### Cache expiration (TTL) and invalidation — planned

TTL means time to live: how long a cached value may remain before expiring.
Invalidation removes or refreshes cached data after the original changes.
Short TTLs reduce staleness but cause more database reads; longer TTLs improve
cache hits but can show older data.

#### Cache stampede — planned

Many requests notice the same cache entry has expired and all query the
database at once. TTL jitter, request coalescing, or a carefully designed
refresh lock can reduce this load.

#### Cache consistency — planned

The database and cache may briefly disagree. Every cached feature needs an
explicit decision about how stale results may be and what happens if Redis is
unavailable. The database should remain the source of truth for important
business data.

#### Hashing beyond passwords

Hashing can also produce a fixed-size fingerprint of data, useful for
integrity checks, lookup keys, or spreading keys across partitions. Password
hashing is a special case: it must be intentionally slow and use a password
hashing algorithm. Do not use a fast general-purpose hash by itself for
password storage.

#### CDN and object storage — planned

A **CDN** stores or serves copies close to users to reduce download delay.
**Object storage** holds files such as product photos or invoices; it is
different from storing structured product rows in PostgreSQL.

#### Memory — an important system resource

Memory is fast temporary workspace used by a running program. A process has
limited memory. Caches, large responses, unbounded queues, and loading whole
files into memory can exhaust it. Measure memory use and apply limits rather
than assuming memory is unlimited.

#### CPU, disk, and network

- **CPU:** computation capacity.
- **Disk/storage:** durable data and file capacity.
- **Network:** communication capacity and delay between systems.

Any one can become a bottleneck. A slow system is not automatically a
database problem.

#### Connection pool

A pool keeps a limited set of reusable database connections. Opening a new
connection for every request is expensive; allowing unlimited connections can
overload the database. Pool size and request concurrency need to fit the
database's limits.

#### Synchronous and asynchronous I/O

With synchronous I/O, a worker waits while an operation such as a network read
finishes. Asynchronous I/O lets a program work on other tasks while waiting.
It can help when many requests spend time waiting on network services, but it
does not make CPU-heavy work automatically faster. Async code still needs
timeouts, limits, and careful use of blocking libraries.

#### Load balancing and horizontal scaling — planned

A load balancer sends requests across multiple application instances.
Horizontal scaling adds more instances; vertical scaling gives one machine
more resources. Stateless API servers are easier to scale horizontally because
any instance can handle the next request.

#### DNS, reverse proxy, and API gateway

- **DNS** translates a human-readable domain name into network addresses.
- A **reverse proxy** receives requests in front of application servers and
  can route traffic, terminate TLS, or apply shared limits.
- An **API gateway** is a managed front door for APIs. It may route requests,
  authenticate clients, enforce quotas, or combine API policies.

These are common production components, but ShopSphere currently exposes the
FastAPI service directly on local port `8000`.

#### Service discovery — planned

A way for one service to find the current network address of another service.
Containers and cloud systems may replace addresses as they restart or scale.
Local Compose uses service names such as `db`; production discovery depends
on its hosting platform.

### F. Reliability and distributed systems

#### Availability and reliability

Availability asks whether the service can be used. Reliability also includes
whether it returns correct results consistently over time. Returning a fast
but incorrect checkout response is not reliable.

#### Redundancy and single point of failure

Redundancy means having more than one component capable of a job. A single
point of failure is one component whose failure stops the service. Redundancy
can improve availability, but only if failover and data correctness are
tested.

#### Timeout — important for all network calls

A timeout is the maximum time the caller waits for another component. Without
timeouts, requests can hang and consume connections or workers indefinitely.
Set a timeout for databases, queues, and external services.

#### Retry and exponential backoff — planned

A retry repeats a failed operation. Exponential backoff increases the wait
between attempts, often with random jitter, so many clients do not all retry
at the same instant.

Retries can make things worse if the failure is permanent or if a non-repeatable
operation is repeated. Retry only suitable errors and make operations
idempotent where possible.

#### Idempotency — planned for checkout and payments

An operation is idempotent if repeating it has the same final effect as
performing it once. For example, a client might send the same order request
again after a timeout. An idempotency key lets the server recognize the
duplicate and return the original result instead of creating another order.

#### Circuit breaker — planned

A circuit breaker temporarily stops calls to a failing dependency. It can
allow the dependency to recover and prevent a chain reaction of slow requests.
It needs sensible timeouts, thresholds, and a recovery test.

#### Bulkhead — planned

A bulkhead isolates resources so one overloaded task cannot consume everything.
For example, payment calls and email jobs could have separate worker pools.
The name comes from ship compartments that limit flooding damage.

#### Queue and worker — planned

A queue holds tasks for later processing. A worker reads tasks and does the
work. This is useful for email or invoice generation that should not delay an
API response.

#### At-most-once, at-least-once, and exactly-once

- **At-most-once:** a message is processed zero or one times; it may be lost.
- **At-least-once:** a message is retried until accepted; duplicates can occur.
- **Exactly-once:** often claimed, but hard to guarantee across independent
  systems. In practice, design for retries and make processing idempotent.

#### Dead-letter queue — planned

A separate holding area for jobs that failed too many times. It keeps bad
messages from blocking normal work and gives operators a way to inspect and
replay them.

#### Outbox pattern — planned

The application saves a database change and a message-to-publish record in
the same database transaction. A separate publisher sends that message to
the broker and marks it sent. This avoids saving an order but losing its event
if the process crashes between the two actions.

#### Saga and compensating action — planned

A saga is a workflow made from multiple steps that may each commit separately.
If a later step fails, a compensating action attempts to undo or counteract
earlier work. For example, a failed payment might release reserved stock.
A compensation is not always a perfect undo; it is an explicit business
action.

#### CQRS — advanced planned lesson

Command Query Responsibility Segregation (CQRS) separates operations that
change data (commands) from operations that read data (queries). It can help
when read and write needs differ significantly, but creates extra models and
consistency work. It does not mean every application needs separate databases.

#### Event sourcing — advanced planned lesson

Instead of storing only the latest state, event sourcing stores a sequence of
events such as `OrderCreated`, `PaymentAccepted`, and `OrderCancelled`. Current
state is rebuilt from those events. This can provide a detailed history, but
requires event versioning, replay, privacy, and storage design.

Do not confuse event sourcing with ordinary event-driven messaging. ShopSphere
plans events for background work, but does not currently use event sourcing.

#### Eventual consistency — planned

Different copies or services may temporarily show different data, but are
expected to converge later. It can improve scale and availability, but user
interfaces and business workflows need to handle the delay.

#### Strong consistency

After a successful write, future reads return that write (subject to the
system's defined guarantees). Strong consistency is valuable for critical
decisions such as stock reservation, but across multiple services it can
increase latency or reduce availability during failures.

It is important to choose consistency per operation: showing a slightly old
product description may be acceptable, but selling the same last item twice
usually is not.

#### Publish/subscribe (pub/sub) — planned

In pub/sub, a publisher announces an event and one or more subscribers receive
it. Unlike a work queue where one worker usually takes a job, multiple
subscribers may each receive the same event for different purposes. Delivery
and duplicate-handling rules still matter.

#### CAP theorem — a simplified distributed-systems lesson

When a network partition prevents nodes from communicating, a distributed
data system cannot always guarantee both a fully consistent answer and
successful responses from every side. The design has to choose which behavior
to favor for that situation.

Do not reduce CAP to “pick any two” for every system. It specifically helps
reason about behavior during network partitions, and real designs have more
details.

#### PACELC — another tradeoff lens

PACELC extends the CAP discussion: during a partition, a system trades
availability against consistency; otherwise, it still trades latency against
consistency. It is a way to ask what a system prefers during failure and during
normal operation.

#### Distributed lock — planned and easy to misuse

A lock coordinates work across multiple processes. A lock can expire while a
slow owner is still working, or a network failure can make ownership
uncertain. Use a database constraint or atomic database update for critical
data invariants whenever possible; do not assume Redis alone prevents
overselling.

### G. Operations, measurement, and recovery

#### Logs, metrics, and traces — planned

- **Logs:** records of events, ideally with time and request information.
- **Metrics:** numeric measurements over time, such as request count or
  response time.
- **Traces:** a connected view of one request as it moves through components.

Together these are the main tools of observability.

#### RED and USE metrics — planned

- **RED** for request-driven services: Rate, Errors, Duration.
- **USE** for resources: Utilization, Saturation, Errors.

They are useful starting checklists, not a replacement for metrics tied to
business outcomes.

#### Testing types for reliable systems

- **Unit test:** checks one small piece of code in isolation.
- **Integration test:** checks that multiple parts work together, such as an
  API route and database.
- **Contract test:** checks that two components agree on their API or message
  format.
- **Load test:** measures behavior under expected or peak traffic.
- **Soak test:** runs sustained traffic to find slow leaks or degradation.
- **Failure-injection test:** intentionally makes a dependency fail to check
  whether recovery behavior works.

The current tests mostly exercise API/database behavior using SQLite. The
other test types are future work.

#### SLIs, SLOs, and SLAs

- **SLI:** a measurement, such as percentage of successful requests.
- **SLO:** an internal target for that measurement.
- **SLA:** a formal promise to a customer, often with consequences if missed.

An SLO should be based on what users need and what can be measured.

#### Error budget

The amount of unreliability allowed by an SLO over a period. If a service
spends the budget too quickly, the team may prioritize reliability work over
new features.

#### Alerting

An alert should tell a person that action is needed. Alert on user impact or
meaningful risk, not every small fluctuation. Include a runbook explaining
what to inspect and what safe actions to take.

#### Backup, disaster recovery, RPO, and RTO

- A **backup** is a recoverable copy of data. A backup is only useful if
  restoration has been tested.
- **Disaster recovery** is the plan for restoring service after a major
  incident.
- **RPO** (recovery point objective) is how much recent data the business can
  afford to lose.
- **RTO** (recovery time objective) is how long the business can be without
  service.

These are planned operations topics; Docker volumes are for local learning,
not a production backup plan.

#### Deployment, rolling updates, and zero downtime — planned

A rolling update replaces application instances gradually. Zero-downtime
deployments require compatible code and database versions during the change.
A migration often follows “expand, migrate data, contract”: add a compatible
structure, update usage, then remove the old structure later.

#### Infrastructure as code and configuration

Infrastructure as code stores repeatable infrastructure definitions as
versioned files. Configuration keeps environment-specific values out of the
code. Compose is used for local services here; production orchestration is
not yet included.

#### Cost and operational complexity

Every database, cache, queue, replica, and service has a cost: money,
maintenance, failure modes, and learning time. A design should justify its
complexity with a requirement or measured problem.

## 12. Suggested learning path, from beginner to advanced

Do not try to build every topic at once. For each step: read the concept,
implement a small feature, write a test, and explain the tradeoff in your own
words.

1. **Run and trace requests.** Explore `/docs`, route handlers, schemas,
   dependency injection, and tests.
2. **Authentication and authorization.** Understand password hashes, JWTs,
   refresh-token rotation, session revocation, and role checks.
3. **Data modeling and SQL.** Learn keys, constraints, indexes, migrations,
   query plans, and transactions.
4. **Pagination and query performance.** Compare offset paging with cursor
   paging; measure before adding indexes.
5. **Concurrency.** Implement carts and inventory reservations; test two
   PostgreSQL transactions competing for the last item.
6. **Idempotency and order state.** Make repeated checkout requests safe and
   define valid order status transitions.
7. **Caching.** Add Redis cache-aside for catalog reads; define invalidation,
   expiry, stale-data, and outage behavior.
8. **Rate limits.** Add distributed limits and test several clients or API
   instances.
9. **Queues and events.** Add one worker, retries, deduplication, dead letters,
   and then an outbox.
10. **Payments and webhooks.** Use a sandbox, verify signatures, deduplicate
    events, and reconcile records.
11. **Security.** Threat-model the API and add email verification, password
    reset, OAuth, audit events, and production secret handling.
12. **Observability.** Add structured logs, metrics, traces, SLOs, dashboards,
    and alerts.
13. **Load and failure testing.** Measure latency and throughput, apply load,
    and test dependency failures.
14. **Scale carefully.** Evaluate replicas, load balancing, read replicas,
    partitioning, or service separation only when measurements justify them.
15. **Operate and recover.** Practice compatible migrations, backups, restore
    drills, RPO/RTO, and runbooks.

## 13. A simple system-design interview structure

For a design question, talk through these stages:

1. **Clarify the goal.** Who uses it? What are the main actions? What is out of
   scope?
2. **State requirements.** Separate what it must do from targets for speed,
   reliability, security, and cost.
3. **Estimate scale.** Roughly estimate users, requests, stored data, and read
   versus write patterns.
4. **Draw the simple design.** Start with clients, API, database, and any
   essential external services.
5. **Describe data.** Identify key entities, relationships, constraints, and
   important queries.
6. **Walk through critical requests.** Explain what each component does and
   where changes are committed.
7. **Discuss failure.** What if the database, cache, queue, or provider is
   slow or unavailable? Where are timeouts and retries needed?
8. **Discuss correctness and security.** Consider duplicate requests,
   simultaneous updates, authentication, authorization, privacy, and abuse.
9. **Find bottlenecks.** Explain what you would measure before proposing
   caching, replicas, sharding, or services.
10. **Explain tradeoffs.** Say what your design makes easier and what it makes
    harder. Name the next step only if a requirement needs it.

## 14. What this project does not claim

The current app is a learning foundation, not production-ready commerce
software. In particular:

- Refresh tokens are returned as JSON; secure browser cookies and CSRF
  protection are future work.
- Access tokens are not revoked immediately on logout; their short expiry
  limits their remaining lifetime.
- Email verification, password reset, OAuth, login rate limiting, and session
  management screens are not built.
- Redis is running locally but is not used by application routes.
- Carts, stock reservations, orders, coupons, payments, and refunds are not
  built.
- No message broker or worker is configured.
- Full-text search, cache, metrics, traces, Kubernetes, CDN, production
  secrets, backups, and high-availability deployment are not implemented.
- SQLite automated tests do not establish PostgreSQL concurrency behavior.

These gaps are useful learning tasks. Add one feature at a time, include a
test, update its status in the docs, and explain why the chosen design fits
the requirement.

## 15. Related project guides

- [Main README: project overview and quick start](../README.md)
- [Feature and concept code map with file and line links](FEATURES_AND_CONCEPTS.md)
- [Step-by-step build plan and tradeoffs](learning-guide.md)
- [Current architecture, request flows, and known limits](architecture.md)
