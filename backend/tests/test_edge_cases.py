from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tests.conftest import SyncASGIClient, register_and_login


def _iso_offset(days: int) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def test_not_found_and_validation_edge_cases(client):
    admin = register_and_login(
        client, "Admin", "edge_adm@ex.com", "Pass123!", admin_secret="TEST-ADMIN-CODE"
    )
    ahdr = {"Authorization": f"Bearer {admin['access_token']}"}

    assert client.get("/api/health").status_code == 200
    assert client.put("/api/events/9999", json={"name": "Nope"}, headers=ahdr).status_code == 404
    assert client.delete("/api/events/9999", headers=ahdr).status_code == 404
    assert client.post("/api/events/9999/book", json={"tickets": 1}, headers=ahdr).status_code == 404
    assert client.post("/api/events/9999/add-seats", json={"seats": 10}, headers=ahdr).status_code == 404
    assert client.post("/api/bookings/9999/cancel", headers=ahdr).status_code == 404

    # Invalid datetime rejected cleanly
    bad_dt = client.post(
        "/api/events",
        json={
            "event_code": "BAD-DT",
            "name": "Bad Date",
            "venue": "Hall",
            "category": "concert",
            "event_datetime": "not-a-date",
            "ticket_price": 25.0,
            "seats_available": 10,
        },
        headers=ahdr,
    )
    assert bad_dt.status_code == 400


def test_search_keyword_include_past_and_seeded_database(tmp_path):
    from app.database import init_db
    from app.main import create_app

    db_file = str(tmp_path / "seeded.db")
    init_db(db_file, seed_defaults=True, seed_sample_events=True)
    app = create_app(db_path=db_file, seed_defaults=False, seed_sample_events=False)
    c = SyncASGIClient(app)

    # Seeded admin can log in
    login = c.post("/api/auth/login", json={"email": "admin@eventbook.com", "password": "Admin123!"})
    assert login.status_code == 200
    hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Seeded sample events are returned
    all_evts = c.get("/api/events", headers=hdr).json()
    assert len(all_evts) == 6

    # Keyword q search + date-only bounds + name filter
    by_q = c.get("/api/events/search", params={"q": "symphony"}, headers=hdr).json()
    assert len(by_q) == 1
    assert by_q[0]["event_code"] == "CON-2026-01"

    by_name = c.get(
        "/api/events/search",
        params={"name": "Summit", "start_date": datetime.now(timezone.utc).strftime("%Y-%m-%d")},
        headers=hdr,
    ).json()
    assert len(by_name) == 1
    assert by_name[0]["event_code"] == "TECH-2026-02"

    # Past event included when include_past=true
    c.post(
        "/api/events",
        json={
            "event_code": "OLD-01",
            "name": "Past Gala",
            "venue": "Old Venue",
            "category": "theatre",
            "event_datetime": _iso_offset(-3),
            "ticket_price": 40.0,
            "seats_available": 15,
        },
        headers=hdr,
    )
    assert len(c.get("/api/events", headers=hdr).json()) == 6
    assert len(c.get("/api/events", params={"include_past": True}, headers=hdr).json()) == 7
