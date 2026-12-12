from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


class SyncASGIClient:
    """Thin synchronous wrapper over httpx.ASGITransport for FastAPI tests."""

    def __init__(self, app):
        self.app = app

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        async def _call():
            transport = httpx.ASGITransport(app=self.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                return await client.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs) -> httpx.Response:
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_event_booking.db"
    monkeypatch.setenv("EVENT_DB_PATH", str(db_file))
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-unit-tests-only")
    monkeypatch.setenv("ADMIN_SECRET", "TEST-ADMIN-CODE")

    from app.database import init_db
    from app.main import create_app

    init_db(str(db_file), seed_defaults=True, seed_sample_events=False)
    app = create_app(db_path=str(db_file), seed_defaults=False, seed_sample_events=False)
    return SyncASGIClient(app)


def register_and_login(
    client: SyncASGIClient,
    name: str,
    email: str,
    password: str,
    admin_secret: str | None = None,
) -> dict:
    payload: dict = {"name": name, "email": email, "password": password}
    if admin_secret is not None:
        payload["admin_secret"] = admin_secret
    reg = client.post("/api/auth/register", json=payload)
    assert reg.status_code == 201, reg.text
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()
