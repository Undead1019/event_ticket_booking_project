from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    db_path: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 180
    admin_secret: str = "INCUBYTE-ADMIN-2026"
    seed_admin_email: str = "admin@eventbook.com"
    seed_admin_password: str = "Admin123!"


def get_settings(db_path_override: str | None = None) -> Settings:
    default_db = str(Path(__file__).resolve().parents[1] / "event_booking.db")
    return Settings(
        db_path=db_path_override or os.getenv("EVENT_DB_PATH", default_db),
        jwt_secret=os.getenv("JWT_SECRET", "dev-event-ticket-booking-secret-change-in-prod-2026"),
        admin_secret=os.getenv("ADMIN_SECRET", "INCUBYTE-ADMIN-2026"),
        seed_admin_email=os.getenv("SEED_ADMIN_EMAIL", "admin@eventbook.com"),
        seed_admin_password=os.getenv("SEED_ADMIN_PASSWORD", "Admin123!"),
    )
