from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from ..schemas import AddSeatsRequest, BookTicketsRequest, BookingResponse, EventResponse
from ..security import get_app_db_path, get_current_user, require_admin
from ..services import BookingService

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
    return BookingService(get_app_db_path(request)).book_tickets(
        event_id=event_id,
        user_id=current_user["id"],
        tickets=payload.tickets,
    )


@router.post("/api/events/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    request: Request,
    _admin: Annotated[dict, Depends(require_admin)],
) -> EventResponse:
    return BookingService(get_app_db_path(request)).add_seats(
        event_id=event_id,
        seats=payload.seats,
    )


@router.get("/api/bookings/me", response_model=list[BookingResponse])
def my_bookings(
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> list[BookingResponse]:
    return BookingService(get_app_db_path(request)).list_user_bookings(current_user["id"])


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> BookingResponse:
    return BookingService(get_app_db_path(request)).cancel_booking(
        booking_id=booking_id,
        user_id=current_user["id"],
    )
