from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from app.models.user import User


def test_register_success(client, db_session):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Smith",
            "email": "alice@example.com",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["success"] is True
    assert body["data"]["email"] == "alice@example.com"
    assert "password_hash" not in body["data"]
    assert "password" not in body["data"]

    stored = db_session.query(User).filter(User.email == "alice@example.com").one()
    assert stored.password_hash != "Password123"


def test_register_duplicate_email(client):
    payload = {"name": "Alice", "email": "dup@example.com", "password": "Password123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 409
    assert res.json()["success"] is False


def test_register_validation_failures(client):
    # Invalid email
    res_email = client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "not-an-email", "password": "Password123"},
    )
    assert res_email.status_code == 422

    # Missing fields
    res_missing = client.post("/api/auth/register", json={"email": "bob@example.com"})
    assert res_missing.status_code == 422

    # Weak password
    res_weak = client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "short"},
    )
    assert res_weak.status_code == 422


def test_login_and_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"name": "Charlie", "email": "charlie@example.com", "password": "Password123"},
    )

    ok_res = client.post(
        "/api/auth/login",
        json={"email": "charlie@example.com", "password": "Password123"},
    )
    assert ok_res.status_code == 200
    data = ok_res.json()["data"]
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "charlie@example.com"

    bad_res = client.post(
        "/api/auth/login",
        json={"email": "charlie@example.com", "password": "WrongPassword99"},
    )
    assert bad_res.status_code == 401
    assert bad_res.json()["success"] is False


def test_protected_endpoints_reject_missing_invalid_expired_and_logged_out_tokens(client):
    # Missing token
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/tasks").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401

    # Invalid token
    assert (
        client.get("/api/projects", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code
        == 401
    )

    # Expired token
    settings = get_settings()
    expired_payload = {
        "sub": "1",
        "jti": "expired-jti",
        "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        "type": "access",
    }
    expired_token = jwt.encode(
        expired_payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    assert (
        client.get("/api/projects", headers={"Authorization": f"Bearer {expired_token}"}).status_code
        == 401
    )

    # Logout revokes token server-side
    client.post(
        "/api/auth/register",
        json={"name": "Dana", "email": "dana@example.com", "password": "Password123"},
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": "dana@example.com", "password": "Password123"},
    )
    token = login_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/auth/me", headers=headers).status_code == 200
    logout_res = client.post("/api/auth/logout", headers=headers)
    assert logout_res.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
