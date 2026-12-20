from fastapi.testclient import TestClient

from tests.conftest import register_customer


def test_registration_login_and_protected_profile(client: TestClient) -> None:
    registered = register_customer(client, "Learner@Example.com")
    assert registered["email"] == "learner@example.com"
    assert "password_hash" not in registered

    tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "LEARNER@example.com", "password": "StrongPassword123!"},
    )
    assert tokens.status_code == 200
    pair = tokens.json()
    assert pair["token_type"] == "bearer"

    profile = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {pair['access_token']}"},
    )
    assert profile.status_code == 200
    assert profile.json()["id"] == registered["id"]


def test_refresh_rotates_and_logout_revokes_tokens(client: TestClient) -> None:
    register_customer(client)
    pair = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "StrongPassword123!"},
    ).json()

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": pair["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_pair = refreshed.json()
    assert new_pair["refresh_token"] != pair["refresh_token"]

    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": pair["refresh_token"]},
    )
    assert reused.status_code == 401

    logged_out = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_pair["refresh_token"]},
    )
    assert logged_out.status_code == 204
    rejected = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_pair["refresh_token"]},
    )
    assert rejected.status_code == 401


def test_duplicate_registration_and_weak_password_are_rejected(client: TestClient) -> None:
    register_customer(client)
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"email": "learner@example.com", "password": "StrongPassword123!"},
    )
    weak = client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "short"},
    )
    assert duplicate.status_code == 409
    assert weak.status_code == 422
