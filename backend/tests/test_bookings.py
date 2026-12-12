from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tests.conftest import register_and_login


def _iso_offset(days: int) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _create_sample_event(client, admin_token: str, code: str = "BOOK-1", days: int = 10, seats: int = 10, price: float = 50.0) -> dict:
    res = client.post(
        "/api/events",
        json={
            "event_code": code,
            "name": f"Show {code}",
            "venue": "Grand Hall",
            "category": "concert",
            "event_datetime": _iso_offset(days),
            "ticket_price": price,
            "seats_available": seats,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_book_tickets_decrements_seats_and_snapshots_price(client):
    admin = register_and_login(client, "Admin", "adm@ex.com", "Pass123!", admin_secret="TEST-ADMIN-CODE")
    user = register_and_login(client, "User", "usr@ex.com", "Pass123!")
    ahdr = {"Authorization": f"Bearer {admin['access_token']}"}
    uhdr = {"Authorization": f"Bearer {user['access_token']}"}

    ev = _create_sample_event(client, admin["access_token"], code="SNAP-1", seats=10, price=75.0)
    book = client.post(f"/api/events/{ev['id']}/book", json={"tickets": 3}, headers=uhdr)
    assert book.status_code == 201, book.text
    b = book.json()
    assert b["tickets"] == 3
    assert b["total_price"] == 225.0
    assert b["status"] == "confirmed"
    assert "booked_at" in b

    # Verify seats decreased from 10 -> 7
    events = client.get("/api/events", headers=uhdr).json()
    assert events[0]["seats_available"] == 7

    # Price update does not mutate existing booking's total_price
    client.put(f"/api/events/{ev['id']}", json={"ticket_price": 150.0}, headers=ahdr)
    my_bookings = client.get("/api/bookings/me", headers=uhdr).json()
    assert len(my_bookings) == 1
    assert my_bookings[0]["total_price"] == 225.0


def test_invalid_ticket_counts_and_overselling_rejected_without_changing_seats(client):
    admin = register_and_login(client, "Admin", "adm2@ex.com", "Pass123!", admin_secret="TEST-ADMIN-CODE")
    user = register_and_login(client, "User", "usr2@ex.com", "Pass123!")
    uhdr = {"Authorization": f"Bearer {user['access_token']}"}

    ev = _create_sample_event(client, admin["access_token"], code="LIM-1", seats=5, price=40.0)

    for bad_payload in [{"tickets": 0}, {"tickets": -2}, {"tickets": 1.5}, {"tickets": 6}]:
        res = client.post(f"/api/events/{ev['id']}/book", json=bad_payload, headers=uhdr)
        assert res.status_code in (400, 422)

    events = client.get("/api/events", headers=uhdr).json()
    assert events[0]["seats_available"] == 5


def test_past_event_cannot_be_booked(client):
    admin = register_and_login(client, "Admin", "adm3@ex.com", "Pass123!", admin_secret="TEST-ADMIN-CODE")
    user = register_and_login(client, "User", "usr3@ex.com", "Pass123!")
    uhdr = {"Authorization": f"Bearer {user['access_token']}"}

    past_ev = _create_sample_event(client, admin["access_token"], code="PAST-9", days=-2, seats=20)
    res = client.post(f"/api/events/{past_ev['id']}/book", json={"tickets": 1}, headers=uhdr)
    assert res.status_code == 400


def test_admin_add_seats_and_rbacs(client):
    admin = register_and_login(client, "Admin", "adm4@ex.com", "Pass123!", admin_secret="TEST-ADMIN-CODE")
    user = register_and_login(client, "User", "usr4@ex.com", "Pass123!")
    ahdr = {"Authorization": f"Bearer {admin['access_token']}"}
    uhdr = {"Authorization": f"Bearer {user['access_token']}"}

    ev = _create_sample_event(client, admin["access_token"], code="SEAT-1", seats=10)
    assert client.post(f"/api/events/{ev['id']}/add-seats", json={"seats": 25}, headers=uhdr).status_code == 403
    assert client.post(f"/api/events/{ev['id']}/add-seats", json={"seats": 0}, headers=ahdr).status_code in (400, 422)

    added = client.post(f"/api/events/{ev['id']}/add-seats", json={"seats": 25}, headers=ahdr)
    assert added.status_code == 200
    assert added.json()["seats_available"] == 35


def test_cancellation_rules_ownership_double_cancel_and_started_event(client):
    admin = register_and_login(client, "Admin", "adm5@ex.com", "Pass123!", admin_secret="TEST-ADMIN-CODE")
    u1 = register_and_login(client, "Alice", "alice5@ex.com", "Pass123!")
    u2 = register_and_login(client, "Bob", "bob5@ex.com", "Pass123!")
    ahdr = {"Authorization": f"Bearer {admin['access_token']}"}
    u1hdr = {"Authorization": f"Bearer {u1['access_token']}"}
    u2hdr = {"Authorization": f"Bearer {u2['access_token']}"}

    ev = _create_sample_event(client, admin["access_token"], code="CAN-1", days=7, seats=10)
    booking = client.post(f"/api/events/{ev['id']}/book", json={"tickets": 4}, headers=u1hdr).json()

    # Another user cannot cancel
    other_cancel = client.post(f"/api/bookings/{booking['id']}/cancel", headers=u2hdr)
    assert other_cancel.status_code == 403

    # Owner cancels -> seats restored 6 -> 10
    ok_cancel = client.post(f"/api/bookings/{booking['id']}/cancel", headers=u1hdr)
    assert ok_cancel.status_code == 200
    assert ok_cancel.json()["status"] == "cancelled"
    assert client.get("/api/events", headers=u1hdr).json()[0]["seats_available"] == 10

    # Double cancel rejected
    dup_cancel = client.post(f"/api/bookings/{booking['id']}/cancel", headers=u1hdr)
    assert dup_cancel.status_code == 400
    assert client.get("/api/events", headers=u1hdr).json()[0]["seats_available"] == 10

    # Booking made before start cannot be cancelled once event has started
    b2 = client.post(f"/api/events/{ev['id']}/book", json={"tickets": 2}, headers=u1hdr).json()
    client.put(f"/api/events/{ev['id']}", json={"event_datetime": _iso_offset(-1)}, headers=ahdr)
    late_cancel = client.post(f"/api/bookings/{b2['id']}/cancel", headers=u1hdr)
    assert late_cancel.status_code == 400
