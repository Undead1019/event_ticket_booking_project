from __future__ import annotations

from tests.conftest import register_and_login


def test_user_can_register_and_login(client):
    res = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "Password123!"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["role"] == "user"
    assert "access_token" in data

    login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    token_data = login.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["user"]["role"] == "user"


def test_duplicate_email_registration_is_rejected(client):
    client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "Password123!"},
    )
    dup = client.post(
        "/api/auth/register",
        json={"name": "Bob 2", "email": "bob@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409


def test_invalid_login_credentials_rejected(client):
    client.post(
        "/api/auth/register",
        json={"name": "Carol", "email": "carol@example.com", "password": "Password123!"},
    )
    bad = client.post(
        "/api/auth/login",
        json={"email": "carol@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401


def test_admin_registration_with_secret_and_protected_me_endpoint(client):
    # Without token -> 401
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    # With wrong admin secret -> rejected
    bad_admin = client.post(
        "/api/auth/register",
        json={
            "name": "FakeAdmin",
            "email": "fake@example.com",
            "password": "Password123!",
            "admin_secret": "WRONG",
        },
    )
    assert bad_admin.status_code == 403

    # With valid admin secret -> role == admin
    auth = register_and_login(
        client,
        name="AdminUser",
        email="admin2@example.com",
        password="Password123!",
        admin_secret="TEST-ADMIN-CODE",
    )
    assert auth["user"]["role"] == "admin"

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {auth['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "admin2@example.com"
