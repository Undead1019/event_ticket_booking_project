from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tests.conftest import register_and_login


def _iso_offset(days: int) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def test_events_require_authentication(client):
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events/search").status_code == 401
    assert (
        client.post(
            "/api/events",
            json={
                "event_code": "EVT-1",
                "name": "Test Event",
                "venue": "Hall A",
                "category": "concert",
                "event_datetime": _iso_offset(10),
                "ticket_price": 50.0,
                "seats_available": 100,
            },
        ).status_code
        == 401
    )


def test_admin_can_create_update_delete_event_but_user_cannot(client):
    user_auth = register_and_login(client, "User", "u1@example.com", "Pass123!")
    admin_auth = register_and_login(
        client, "Admin", "a1@example.com", "Pass123!", admin_secret="TEST-ADMIN-CODE"
    )
    user_hdr = {"Authorization": f"Bearer {user_auth['access_token']}"}
    admin_hdr = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    payload = {
        "event_code": "CON-101",
        "name": "Jazz Under Stars",
        "venue": "Blue Note",
        "category": "concert",
        "event_datetime": _iso_offset(15),
        "ticket_price": 75.0,
        "seats_available": 120,
    }

    # Non-admin blocked
    assert client.post("/api/events", json=payload, headers=user_hdr).status_code == 403

    # Admin creates
    created = client.post("/api/events", json=payload, headers=admin_hdr)
    assert created.status_code == 201
    evt = created.json()
    assert evt["event_code"] == "CON-101"

    # Non-admin cannot update or delete
    assert client.put(f"/api/events/{evt['id']}", json={"ticket_price": 80.0}, headers=user_hdr).status_code == 403
    assert client.delete(f"/api/events/{evt['id']}", headers=user_hdr).status_code == 403

    # Admin updates
    updated = client.put(
        f"/api/events/{evt['id']}",
        json={"venue": "Royal Hall", "ticket_price": 90.0},
        headers=admin_hdr,
    )
    assert updated.status_code == 200
    assert updated.json()["venue"] == "Royal Hall"
    assert updated.json()["ticket_price"] == 90.0

    # Admin deletes
    deleted = client.delete(f"/api/events/{evt['id']}", headers=admin_hdr)
    assert deleted.status_code == 200
    assert client.get("/api/events", headers=user_hdr).json() == []


def test_duplicate_event_code_rejected_on_create_and_update(client):
    admin = register_and_login(
        client, "Admin", "a2@example.com", "Pass123!", admin_secret="TEST-ADMIN-CODE"
    )
    hdr = {"Authorization": f"Bearer {admin['access_token']}"}

    e1 = client.post(
        "/api/events",
        json={
            "event_code": "UNIQ-01",
            "name": "Event One",
            "venue": "Venue A",
            "category": "conference",
            "event_datetime": _iso_offset(5),
            "ticket_price": 40.0,
            "seats_available": 50,
        },
        headers=hdr,
    )
    assert e1.status_code == 201

    dup = client.post(
        "/api/events",
        json={
            "event_code": "uniq-01",
            "name": "Event Duplicate",
            "venue": "Venue B",
            "category": "conference",
            "event_datetime": _iso_offset(6),
            "ticket_price": 60.0,
            "seats_available": 50,
        },
        headers=hdr,
    )
    assert dup.status_code == 409

    e2 = client.post(
        "/api/events",
        json={
            "event_code": "UNIQ-02",
            "name": "Event Two",
            "venue": "Venue B",
            "category": "sports",
            "event_datetime": _iso_offset(8),
            "ticket_price": 60.0,
            "seats_available": 50,
        },
        headers=hdr,
    )
    assert e2.status_code == 201
    e2_id = e2.json()["id"]

    # Updating e2's code to UNIQ-01 must fail
    upd_dup = client.put(
        f"/api/events/{e2_id}",
        json={"event_code": "UNIQ-01"},
        headers=hdr,
    )
    assert upd_dup.status_code == 409


def test_upcoming_list_excludes_past_and_search_filters_work(client):
    admin = register_and_login(
        client, "Admin", "a3@example.com", "Pass123!", admin_secret="TEST-ADMIN-CODE"
    )
    user = register_and_login(client, "User", "u3@example.com", "Pass123!")
    ahdr = {"Authorization": f"Bearer {admin['access_token']}"}
    uhdr = {"Authorization": f"Bearer {user['access_token']}"}

    events = [
        {
            "event_code": "PAST-1",
            "name": "Old Show",
            "venue": "Old Arena",
            "category": "concert",
            "event_datetime": _iso_offset(-5),
            "ticket_price": 50.0,
            "seats_available": 100,
        },
        {
            "event_code": "FUT-1",
            "name": "Rock Marathon",
            "venue": "Madison Square",
            "category": "concert",
            "event_datetime": _iso_offset(10),
            "ticket_price": 120.0,
            "seats_available": 80,
        },
        {
            "event_code": "FUT-2",
            "name": "PyCon Summit",
            "venue": "Convention Center",
            "category": "conference",
            "event_datetime": _iso_offset(25),
            "ticket_price": 45.0,
            "seats_available": 200,
        },
    ]
    for ev in events:
        assert client.post("/api/events", json=ev, headers=ahdr).status_code == 201

    upcoming = client.get("/api/events", headers=uhdr)
    assert upcoming.status_code == 200
    codes = [e["event_code"] for e in upcoming.json()]
    assert codes == ["FUT-1", "FUT-2"]

    by_cat = client.get("/api/events/search", params={"category": "conference"}, headers=uhdr)
    assert by_cat.status_code == 200
    assert [e["event_code"] for e in by_cat.json()] == ["FUT-2"]

    by_price = client.get("/api/events/search", params={"min_price": 100, "max_price": 150}, headers=uhdr)
    assert [e["event_code"] for e in by_price.json()] == ["FUT-1"]

    by_venue = client.get("/api/events/search", params={"venue": "madison"}, headers=uhdr)
    assert [e["event_code"] for e in by_venue.json()] == ["FUT-1"]

    by_date = client.get(
        "/api/events/search",
        params={"start_date": _iso_offset(20), "end_date": _iso_offset(30)},
        headers=uhdr,
    )
    assert [e["event_code"] for e in by_date.json()] == ["FUT-2"]
