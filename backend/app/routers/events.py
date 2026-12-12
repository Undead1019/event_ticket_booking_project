from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from ..schemas import EventCreateRequest, EventResponse, EventUpdateRequest
from ..security import get_app_db_path, get_current_user, require_admin
from ..services import EventService

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> EventResponse:
    return EventService(get_app_db_path(request)).create(payload)


@router.get("", response_model=list[EventResponse])
def list_upcoming_events(
    request: Request,
    _user: Annotated[dict, Depends(get_current_user)],
    include_past: bool = Query(default=False),
) -> list[EventResponse]:
    return EventService(get_app_db_path(request)).list_events(include_past=include_past)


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
    return EventService(get_app_db_path(request)).search(
        q=q,
        name=name,
        venue=venue,
        category=category,
        start_date=start_date,
        end_date=end_date,
        min_price=min_price,
        max_price=max_price,
        include_past=include_past,
    )


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    payload: EventUpdateRequest,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> EventResponse:
    return EventService(get_app_db_path(request)).update(event_id, payload)


@router.delete("/{event_id}")
def delete_event(
    event_id: int,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> dict:
    return EventService(get_app_db_path(request)).delete(event_id)
