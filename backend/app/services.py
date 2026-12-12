from __future__ import annotations

from datetime import datetime, timezone

from .config import get_settings
from .database import get_connection, parse_utc_iso, to_utc_iso, utc_now_iso
from .exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from .schemas import (
    AuthTokenResponse,
    BookingResponse,
    EventCreateRequest,
    EventResponse,
    EventUpdateRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from .security import create_access_token, hash_password, verify_password


def _normalize_date_bound(raw: str, is_end: bool) -> str:
    s = raw.strip()
    if len(s) == 10:
        return f"{s}T23:59:59Z" if is_end else f"{s}T00:00:00Z"
    return to_utc_iso(s)


def _safe_parse_iso(raw: str) -> str:
    try:
        return to_utc_iso(raw)
    except ValueError as exc:
        raise BusinessRuleError("Invalid ISO-8601 datetime format.") from exc


class AuthService:
    """Encapsulates user registration, credential verification, and JWT issuance."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self.settings = get_settings(db_path)

    def register(self, payload: UserRegisterRequest) -> AuthTokenResponse:
        role = "user"
        if payload.admin_secret is not None:
            if payload.admin_secret != self.settings.admin_secret:
                raise ForbiddenError("Invalid administrator invite code.")
            role = "admin"

        pw_hash = hash_password(payload.password)
        created_at = utc_now_iso()

        with get_connection(self.db_path) as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE email = ?", (payload.email,)
            ).fetchone()
            if existing is not None:
                raise ConflictError("An account with this email already exists.")

            cur = conn.execute(
                """
                INSERT INTO users (name, email, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (payload.name.strip(), payload.email, pw_hash, role, created_at),
            )
            row = conn.execute(
                "SELECT id, name, email, role, created_at FROM users WHERE id = ?",
                (int(cur.lastrowid),),
            ).fetchone()

        user = UserResponse(**dict(row))
        token = create_access_token(user.id, user.email, user.role, self.settings)
        return AuthTokenResponse(access_token=token, user=user)

    def login(self, payload: UserLoginRequest) -> AuthTokenResponse:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, name, email, password_hash, role, created_at FROM users WHERE email = ?",
                (payload.email,),
            ).fetchone()

        if row is None or not verify_password(payload.password, row["password_hash"]):
            raise UnauthorizedError("Invalid email or password.")

        user = UserResponse(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=row["role"],
            created_at=row["created_at"],
        )
        token = create_access_token(user.id, user.email, user.role, self.settings)
        return AuthTokenResponse(access_token=token, user=user)


class EventService:
    """Handles event lifecycle, unique event code enforcement, and search queries."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def create(self, payload: EventCreateRequest) -> EventResponse:
        dt_iso = _safe_parse_iso(payload.event_datetime)
        created_at = utc_now_iso()

        with get_connection(self.db_path) as conn:
            dup = conn.execute(
                "SELECT id FROM events WHERE event_code = ?", (payload.event_code,)
            ).fetchone()
            if dup is not None:
                raise ConflictError(f"Event code '{payload.event_code}' already exists.")

            cur = conn.execute(
                """
                INSERT INTO events (
                    event_code, name, venue, category, event_datetime,
                    ticket_price, seats_available, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.event_code,
                    payload.name.strip(),
                    payload.venue.strip(),
                    payload.category,
                    dt_iso,
                    float(payload.ticket_price),
                    int(payload.seats_available),
                    created_at,
                ),
            )
            row = conn.execute("SELECT * FROM events WHERE id = ?", (cur.lastrowid,)).fetchone()
        return EventResponse(**dict(row))

    def list_events(self, include_past: bool = False) -> list[EventResponse]:
        with get_connection(self.db_path) as conn:
            if include_past:
                rows = conn.execute("SELECT * FROM events ORDER BY event_datetime ASC").fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM events WHERE event_datetime > ? ORDER BY event_datetime ASC",
                    (utc_now_iso(),),
                ).fetchall()
        return [EventResponse(**dict(r)) for r in rows]

    def search(
        self,
        *,
        q: str | None = None,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        include_past: bool = False,
    ) -> list[EventResponse]:
        clauses: list[str] = []
        params: list[object] = []

        if not include_past:
            clauses.append("event_datetime > ?")
            params.append(utc_now_iso())
        if q and q.strip():
            like = f"%{q.strip().lower()}%"
            clauses.append("(LOWER(name) LIKE ? OR LOWER(venue) LIKE ? OR LOWER(event_code) LIKE ?)")
            params.extend([like, like, like])
        if name and name.strip():
            clauses.append("LOWER(name) LIKE ?")
            params.append(f"%{name.strip().lower()}%")
        if venue and venue.strip():
            clauses.append("LOWER(venue) LIKE ?")
            params.append(f"%{venue.strip().lower()}%")
        if category and category.strip() and category.strip().lower() != "all":
            clauses.append("LOWER(category) = ?")
            params.append(category.strip().lower())
        if start_date and start_date.strip():
            clauses.append("event_datetime >= ?")
            params.append(_normalize_date_bound(start_date, is_end=False))
        if end_date and end_date.strip():
            clauses.append("event_datetime <= ?")
            params.append(_normalize_date_bound(end_date, is_end=True))
        if min_price is not None:
            clauses.append("ticket_price >= ?")
            params.append(float(min_price))
        if max_price is not None:
            clauses.append("ticket_price <= ?")
            params.append(float(max_price))

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM events {where_sql} ORDER BY event_datetime ASC"
        with get_connection(self.db_path) as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [EventResponse(**dict(r)) for r in rows]

    def update(self, event_id: int, payload: EventUpdateRequest) -> EventResponse:
        with get_connection(self.db_path) as conn:
            existing = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            if existing is None:
                raise NotFoundError(f"Event {event_id} not found.")

            updates: dict[str, object] = {}
            if payload.event_code is not None:
                dup = conn.execute(
                    "SELECT id FROM events WHERE event_code = ? AND id != ?",
                    (payload.event_code, event_id),
                ).fetchone()
                if dup is not None:
                    raise ConflictError(
                        f"Event code '{payload.event_code}' is already used by another event."
                    )
                updates["event_code"] = payload.event_code
            if payload.name is not None:
                updates["name"] = payload.name.strip()
            if payload.venue is not None:
                updates["venue"] = payload.venue.strip()
            if payload.category is not None:
                updates["category"] = payload.category
            if payload.event_datetime is not None:
                updates["event_datetime"] = _safe_parse_iso(payload.event_datetime)
            if payload.ticket_price is not None:
                updates["ticket_price"] = float(payload.ticket_price)
            if payload.seats_available is not None:
                updates["seats_available"] = int(payload.seats_available)

            if updates:
                set_sql = ", ".join(f"{col} = ?" for col in updates)
                conn.execute(
                    f"UPDATE events SET {set_sql} WHERE id = ?",
                    (*updates.values(), event_id),
                )
            updated = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        return EventResponse(**dict(updated))

    def delete(self, event_id: int) -> dict:
        with get_connection(self.db_path) as conn:
            existing = conn.execute("SELECT id FROM events WHERE id = ?", (event_id,)).fetchone()
            if existing is None:
                raise NotFoundError(f"Event {event_id} not found.")
            conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
        return {"deleted": True, "id": event_id}


class BookingService:
    """Enforces booking, seat inventory, and cancellation business invariants."""

    _BOOKING_JOIN_SQL = """
        SELECT b.*, e.event_code, e.name AS event_name, e.venue, e.category, e.event_datetime
        FROM bookings b
        JOIN events e ON e.id = b.event_id
    """

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def book_tickets(self, event_id: int, user_id: int, tickets: int) -> BookingResponse:
        if tickets < 1:
            raise BusinessRuleError("Number of tickets must be a whole number of at least 1.")

        now_dt = datetime.now(timezone.utc)
        booked_at = utc_now_iso()

        with get_connection(self.db_path) as conn:
            event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            if event is None:
                raise NotFoundError(f"Event {event_id} not found.")

            if parse_utc_iso(event["event_datetime"]) <= now_dt:
                raise BusinessRuleError(
                    "Cannot book tickets for an event that has already started or passed."
                )

            if tickets > event["seats_available"]:
                raise BusinessRuleError(
                    f"Requested {tickets} tickets, but only {event['seats_available']} seats remain."
                )

            upd = conn.execute(
                """
                UPDATE events
                SET seats_available = seats_available - ?
                WHERE id = ? AND seats_available >= ?
                """,
                (tickets, event_id, tickets),
            )
            if upd.rowcount != 1:
                raise BusinessRuleError("Insufficient seats available.")

            total_price = round(float(event["ticket_price"]) * int(tickets), 2)
            cur = conn.execute(
                """
                INSERT INTO bookings (user_id, event_id, tickets, total_price, booked_at, status)
                VALUES (?, ?, ?, ?, ?, 'confirmed')
                """,
                (user_id, event_id, int(tickets), total_price, booked_at),
            )
            row = conn.execute(
                f"{self._BOOKING_JOIN_SQL} WHERE b.id = ?",
                (int(cur.lastrowid),),
            ).fetchone()
        return BookingResponse(**dict(row))

    def add_seats(self, event_id: int, seats: int) -> EventResponse:
        if seats < 1:
            raise BusinessRuleError("Seats to add must be a whole number of at least 1.")

        with get_connection(self.db_path) as conn:
            event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            if event is None:
                raise NotFoundError(f"Event {event_id} not found.")
            conn.execute(
                "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                (int(seats), event_id),
            )
            updated = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        return EventResponse(**dict(updated))

    def list_user_bookings(self, user_id: int) -> list[BookingResponse]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                f"{self._BOOKING_JOIN_SQL} WHERE b.user_id = ? ORDER BY b.booked_at DESC, b.id DESC",
                (user_id,),
            ).fetchall()
        return [BookingResponse(**dict(r)) for r in rows]

    def cancel_booking(self, booking_id: int, user_id: int) -> BookingResponse:
        now_dt = datetime.now(timezone.utc)
        with get_connection(self.db_path) as conn:
            booking = conn.execute(
                f"{self._BOOKING_JOIN_SQL} WHERE b.id = ?",
                (booking_id,),
            ).fetchone()
            if booking is None:
                raise NotFoundError(f"Booking {booking_id} not found.")
            if booking["user_id"] != user_id:
                raise ForbiddenError("You can only cancel your own bookings.")
            if booking["status"] == "cancelled":
                raise BusinessRuleError("This booking has already been cancelled.")
            if parse_utc_iso(booking["event_datetime"]) <= now_dt:
                raise BusinessRuleError("Cannot cancel a booking after the event has started.")

            conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            conn.execute(
                "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                (int(booking["tickets"]), int(booking["event_id"])),
            )
            updated = conn.execute(
                f"{self._BOOKING_JOIN_SQL} WHERE b.id = ?",
                (booking_id,),
            ).fetchone()
        return BookingResponse(**dict(updated))
