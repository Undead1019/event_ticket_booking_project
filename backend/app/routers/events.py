from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from ..database import get_connection, to_utc_iso, utc_now_iso
from ..exceptions import BusinessRuleError, ConflictError, NotFoundError
from ..schemas import EventCreateRequest, EventResponse, EventUpdateRequest
from ..security import get_app_db_path, get_current_user, require_admin

router = APIRouter(prefix="/api/events", tags=["events"])


def _normalize_date_bound(raw: str, is_end: bool) -> str:
    s = raw.strip()
    if len(s) == 10:
        return f"{s}T23:59:59Z" if is_end else f"{s}T00:00:00Z"
    return to_utc_iso(s)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> EventResponse:
    db = get_app_db_path(request)
    try:
        dt_iso = to_utc_iso(payload.event_datetime)
    except ValueError as exc:
        raise BusinessRuleError("Invalid event_datetime format. Use ISO-8601.") from exc

    created_at = utc_now_iso()
    with get_connection(db) as conn:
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


@router.get("", response_model=list[EventResponse])
def list_upcoming_events(
    request: Request,
    _user: Annotated[dict, Depends(get_current_user)],
    include_past: bool = Query(default=False),
) -> list[EventResponse]:
    db = get_app_db_path(request)
    now_iso = utc_now_iso()
    with get_connection(db) as conn:
        if include_past:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY event_datetime ASC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM events WHERE event_datetime > ? ORDER BY event_datetime ASC",
                (now_iso,),
            ).fetchall()
    return [EventResponse(**dict(r)) for r in rows]


@router.get("/search", response_model=list[EventResponse])
def search_events(
    request: Request,
    _user: Annotated[dict, Depends(get_current_user)],
    q: str | None = Query(default=None),
    name: str | None = Query(default=None),
    venue: str | None = Query(default=None),
    category: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    include_past: bool = Query(default=False),
) -> list[EventResponse]:
    db = get_app_db_path(request)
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

    with get_connection(db) as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
    return [EventResponse(**dict(r)) for r in rows]


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    payload: EventUpdateRequest,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> EventResponse:
    db = get_app_db_path(request)
    with get_connection(db) as conn:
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
                raise ConflictError(f"Event code '{payload.event_code}' is already used by another event.")
            updates["event_code"] = payload.event_code
        if payload.name is not None:
            updates["name"] = payload.name.strip()
        if payload.venue is not None:
            updates["venue"] = payload.venue.strip()
        if payload.category is not None:
            updates["category"] = payload.category
        if payload.event_datetime is not None:
            try:
                updates["event_datetime"] = to_utc_iso(payload.event_datetime)
            except ValueError as exc:
                raise BusinessRuleError("Invalid event_datetime format.") from exc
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


@router.delete("/{event_id}")
def delete_event(
    event_id: int,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> dict:
    db = get_app_db_path(request)
    with get_connection(db) as conn:
        existing = conn.execute("SELECT id FROM events WHERE id = ?", (event_id,)).fetchone()
        if existing is None:
            raise NotFoundError(f"Event {event_id} not found.")
        conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    return {"deleted": True, "id": event_id}
