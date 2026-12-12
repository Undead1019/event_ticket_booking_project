from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .database import get_connection, init_db, utc_now_iso
from .exceptions import ConflictError, DomainError, ForbiddenError, UnauthorizedError
from .schemas import AuthTokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from .routers import bookings as bookings_router
from .routers import events as events_router
from .security import (
    create_access_token,
    get_app_db_path,
    get_current_user,
    hash_password,
    verify_password,
)


def create_app(
    db_path: str | None = None,
    seed_defaults: bool = True,
    seed_sample_events: bool = True,
) -> FastAPI:
    resolved_db = db_path or get_settings().db_path

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_db(
            resolved_db,
            seed_defaults=seed_defaults,
            seed_sample_events=seed_sample_events,
        )
        yield

    application = FastAPI(
        title="Event Ticket Booking System API",
        version="1.0.0",
        description="TDD Kata: Event Ticket Booking System with JWT Auth, SQLite persistence, and Booking rules.",
        lifespan=lifespan,
    )
    application.state.db_path = resolved_db

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @application.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @application.post(
        "/api/auth/register",
        response_model=AuthTokenResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def register(payload: UserRegisterRequest, request: Request) -> AuthTokenResponse:
        db = get_app_db_path(request)
        settings = get_settings(db)

        role = "user"
        if payload.admin_secret is not None:
            if payload.admin_secret != settings.admin_secret:
                raise ForbiddenError("Invalid administrator invite code.")
            role = "admin"

        pw_hash = hash_password(payload.password)
        created_at = utc_now_iso()

        with get_connection(db) as conn:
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
            user_id = int(cur.lastrowid)
            row = conn.execute(
                "SELECT id, name, email, role, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

        user = UserResponse(**dict(row))
        token = create_access_token(user.id, user.email, user.role, settings)
        return AuthTokenResponse(access_token=token, user=user)

    @application.post("/api/auth/login", response_model=AuthTokenResponse)
    def login(payload: UserLoginRequest, request: Request) -> AuthTokenResponse:
        db = get_app_db_path(request)
        settings = get_settings(db)

        with get_connection(db) as conn:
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
        token = create_access_token(user.id, user.email, user.role, settings)
        return AuthTokenResponse(access_token=token, user=user)

    @application.get("/api/auth/me", response_model=UserResponse)
    def me(current_user: Annotated[dict, Depends(get_current_user)]) -> UserResponse:
        return UserResponse(**current_user)

    application.include_router(events_router.router)
    application.include_router(bookings_router.router)

    return application


app = create_app()
