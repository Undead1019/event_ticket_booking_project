from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from ..database import get_connection, parse_utc_iso, utc_now_iso
from ..exceptions import BusinessRuleError, ForbiddenError, NotFoundError
from ..schemas import AddSeatsRequest, BookTicketsRequest, BookingResponse, EventResponse
from ..security import get_app_db_path, get_current_user, require_admin

router = APIRouter(tags=["bookings"])


@router.post(
    "/api/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_tickets(
    event_id: int,
    payload: BookTicketsRequest,
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> BookingResponse:
    if payload.tickets < 1:
        raise BusinessRuleError("Number of tickets must be a whole number of at least 1.")

    db = get_app_db_path(request)
    now_dt = datetime.now(timezone.utc)
    booked_at = utc_now_iso()

    with get_connection(db) as conn:
        event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if event is None:
            raise NotFoundError(f"Event {event_id} not found.")

        event_dt = parse_utc_iso(event["event_datetime"])
        if event_dt <= now_dt:
            raise BusinessRuleError("Cannot book tickets for an event that has already started or passed.")

        if payload.tickets > event["seats_available"]:
            raise BusinessRuleError(
                f"Requested {payload.tickets} tickets, but only {event['seats_available']} seats remain."
            )

        # Atomic conditional decrement prevents race-condition overselling
        upd = conn.execute(
            """
            UPDATE events
            SET seats_available = seats_available - ?
            WHERE id = ? AND seats_available >= ?
            """,
            (payload.tickets, event_id, payload.tickets),
        )
        if upd.rowcount != 1:
            raise BusinessRuleError("Insufficient seats available.")

        total_price = round(float(event["ticket_price"]) * int(payload.tickets), 2)
        cur = conn.execute(
            """
            INSERT INTO bookings (user_id, event_id, tickets, total_price, booked_at, status)
            VALUES (?, ?, ?, ?, ?, 'confirmed')
            """,
            (current_user["id"], event_id, int(payload.tickets), total_price, booked_at),
        )
        booking_id = int(cur.lastrowid)
        row = conn.execute(
            """
            SELECT b.*, e.event_code, e.name AS event_name, e.venue, e.category, e.event_datetime
            FROM bookings b
            JOIN events e ON e.id = b.event_id
            WHERE b.id = ?
            """,
            (booking_id,),
        ).fetchone()

    return BookingResponse(**dict(row))


@router.post("/api/events/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> EventResponse:
    if payload.seats < 1:
        raise BusinessRuleError("Seats to add must be a whole number of at least 1.")

    db = get_app_db_path(request)
    with get_connection(db) as conn:
        event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if event is None:
            raise NotFoundError(f"Event {event_id} not found.")

        conn.execute(
            "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
            (int(payload.seats), event_id),
        )
        updated = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    return EventResponse(**dict(updated))


@router.get("/api/bookings/me", response_model=list[BookingResponse])
def my_bookings(
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> list[BookingResponse]:
    db = get_app_db_path(request)
    with get_connection(db) as conn:
        rows = conn.execute(
            """
            SELECT b.*, e.event_code, e.name AS event_name, e.venue, e.category, e.event_datetime
            FROM bookings b
            JOIN events e ON e.id = b.event_id
            WHERE b.user_id = ?
            ORDER BY b.booked_at DESC, b.id DESC
            """,
            (current_user["id"],),
        ).fetchall()
    return [BookingResponse(**dict(r)) for r in rows]


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> BookingResponse:
    db = get_app_db_path(request)
    now_dt = datetime.now(timezone.utc)

    with get_connection(db) as conn:
        booking = conn.execute(
            """
            SELECT b.*, e.event_code, e.name AS event_name, e.venue, e.category, e.event_datetime
            FROM bookings b
            JOIN events e ON e.id = b.event_id
            WHERE b.id = ?
            """,
            (booking_id,),
        ).fetchone()
        if booking is None:
            raise NotFoundError(f"Booking {booking_id} not found.")

        if booking["user_id"] != current_user["id"]:
            raise ForbiddenError("You can only cancel your own bookings.")

        if booking["status"] == "cancelled":
            raise BusinessRuleError("This booking has already been cancelled.")

        event_dt = parse_utc_iso(booking["event_datetime"])
        if event_dt <= now_dt:
            raise BusinessRuleError("Cannot cancel a booking after the event has started.")

        conn.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ?",
            (booking_id,),
        )
        conn.execute(
            "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
            (int(booking["tickets"]), int(booking["event_id"])),
        )
        updated = conn.execute(
            """
            SELECT b.*, e.event_code, e.name AS event_name, e.venue, e.category, e.event_datetime
            FROM bookings b
            JOIN events e ON e.id = b.event_id
            WHERE b.id = ?
            """,
            (booking_id,),
        ).fetchone()

    return BookingResponse(**dict(updated))
