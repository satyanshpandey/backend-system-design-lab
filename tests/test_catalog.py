from fastapi.testclient import TestClient
from sqlalchemy import update

from app.db import SessionLocal
from app.models import User
from tests.conftest import register_customer


def test_product_listing_pagination_and_health(client: TestClient) -> None:
    live = client.get("/health/live")
    ready = client.get("/health/ready")
    products = client.get("/api/v1/products?limit=1&offset=0")

    assert live.status_code == 200
    assert ready.status_code == 200
    assert products.status_code == 200
    assert products.json() == {"items": [], "total": 0, "limit": 1, "offset": 0}


def test_product_writes_require_admin(client: TestClient) -> None:
    register_customer(client)
    tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "StrongPassword123!"},
    ).json()

    response = client.post(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={
            "sku": "BOOK-001",
            "name": "Systems Design",
            "price_cents": 2500,
            "stock_count": 5,
        },
    )
    assert response.status_code == 403


def test_admin_product_update_rejects_stale_version(client: TestClient) -> None:
    register_customer(client)
    with SessionLocal.begin() as db:
        db.execute(update(User).values(role="admin"))
    tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "StrongPassword123!"},
    ).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    created = client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "sku": "BOOK-001",
            "name": "Systems Design",
            "price_cents": 2500,
            "stock_count": 5,
        },
    )
    assert created.status_code == 201
    product_id = created.json()["id"]

    first_update = client.patch(
        f"/api/v1/products/{product_id}",
        headers=headers,
        json={"name": "Distributed Systems", "version": 1},
    )
    stale_update = client.patch(
        f"/api/v1/products/{product_id}",
        headers=headers,
        json={"name": "Overwritten Name", "version": 1},
    )
    null_update = client.patch(
        f"/api/v1/products/{product_id}",
        headers=headers,
        json={"name": None, "version": 2},
    )

    assert first_update.status_code == 200
    assert first_update.json()["version"] == 2
    assert stale_update.status_code == 409
    assert null_update.status_code == 422
