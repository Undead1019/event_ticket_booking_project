from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, StrictInt, field_validator


class UserRegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=6, max_length=128)
    admin_secret: str | None = Field(default=None)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        clean = v.strip().lower()
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Invalid email address.")
        return clean


class UserLoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: Literal["user", "admin"]
    created_at: str


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class EventCreateRequest(BaseModel):
    event_code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=160)
    venue: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=2, max_length=60)
    event_datetime: str
    ticket_price: float = Field(ge=0.0)
    seats_available: StrictInt = Field(ge=0)

    @field_validator("event_code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("category")
    @classmethod
    def normalize_cat(cls, v: str) -> str:
        return v.strip().lower()


class EventUpdateRequest(BaseModel):
    event_code: str | None = Field(default=None, min_length=2, max_length=40)
    name: str | None = Field(default=None, min_length=2, max_length=160)
    venue: str | None = Field(default=None, min_length=2, max_length=160)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    event_datetime: str | None = None
    ticket_price: float | None = Field(default=None, ge=0.0)
    seats_available: StrictInt | None = Field(default=None, ge=0)

    @field_validator("event_code")
    @classmethod
    def normalize_code(cls, v: str | None) -> str | None:
        return v.strip().upper() if v is not None else None

    @field_validator("category")
    @classmethod
    def normalize_cat(cls, v: str | None) -> str | None:
        return v.strip().lower() if v is not None else None


class EventResponse(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: str
    ticket_price: float
    seats_available: int
    created_at: str


class BookTicketsRequest(BaseModel):
    tickets: StrictInt


class AddSeatsRequest(BaseModel):
    seats: StrictInt


class BookingResponse(BaseModel):
    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: float
    booked_at: str
    status: Literal["confirmed", "cancelled"]
    event_code: str | None = None
    event_name: str | None = None
    venue: str | None = None
    category: str | None = None
    event_datetime: str | None = None
