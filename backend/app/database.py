from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator

from argon2 import PasswordHasher

from .config import get_settings

_ph = PasswordHasher()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_utc_iso(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_utc_iso(value: str | datetime) -> str:
    return parse_utc_iso(value).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@contextmanager
def get_connection(db_path: str) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str, seed_defaults: bool = True, seed_sample_events: bool = False) -> None:
    """Create persistent SQLite schema and optionally seed default admin & sample events."""
    settings = get_settings(db_path)
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'admin')),
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                venue TEXT NOT NULL,
                category TEXT NOT NULL,
                event_datetime TEXT NOT NULL,
                ticket_price REAL NOT NULL CHECK(ticket_price >= 0),
                seats_available INTEGER NOT NULL CHECK(seats_available >= 0),
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                event_id INTEGER NOT NULL,
                tickets INTEGER NOT NULL CHECK(tickets >= 1),
                total_price REAL NOT NULL,
                booked_at TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('confirmed', 'cancelled')),
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(event_id) REFERENCES events(id) ON DELETE CASCADE
            );
            """
        )

        if seed_defaults:
            existing_admin = conn.execute(
                "SELECT id FROM users WHERE email = ?", (settings.seed_admin_email,)
            ).fetchone()
            if not existing_admin:
                conn.execute(
                    """
                    INSERT INTO users (name, email, password_hash, role, created_at)
                    VALUES (?, ?, ?, 'admin', ?)
                    """,
                    (
                        "Platform Admin",
                        settings.seed_admin_email,
                        _ph.hash(settings.seed_admin_password),
                        utc_now_iso(),
                    ),
                )

        if seed_sample_events:
            count = conn.execute("SELECT COUNT(*) AS c FROM events").fetchone()["c"]
            if count == 0:
                now = datetime.now(timezone.utc)
                samples = [
                    (
                        "CON-2026-01",
                        "Midnight Symphony Live",
                        "Royal Albert Hall, London",
                        "concert",
                        (now + timedelta(days=12)).replace(hour=19, minute=30, second=0, microsecond=0),
                        85.0,
                        140,
                    ),
                    (
                        "TECH-2026-02",
                        "AI Systems Summit 2026",
                        "Moscone Center, San Francisco",
                        "conference",
                        (now + timedelta(days=24)).replace(hour=9, minute=0, second=0, microsecond=0),
                        249.0,
                        85,
                    ),
                    (
                        "SPT-2026-03",
                        "Premier League Derby Final",
                        "Wembley Stadium, London",
                        "sports",
                        (now + timedelta(days=18)).replace(hour=17, minute=0, second=0, microsecond=0),
                        160.0,
                        42,
                    ),
                    (
                        "THR-2026-04",
                        "The Glass Menagerie Revival",
                        "Lyceum Theatre, New York",
                        "theatre",
                        (now + timedelta(days=9)).replace(hour=20, minute=0, second=0, microsecond=0),
                        110.0,
                        0,
                    ),
                    (
                        "CON-2026-05",
                        "Neon Horizon Electronic Fest",
                        "Red Rocks Amphitheatre, Denver",
                        "concert",
                        (now + timedelta(days=35)).replace(hour=21, minute=0, second=0, microsecond=0),
                        120.0,
                        320,
                    ),
                    (
                        "CONF-2026-06",
                        "Clean Code & Craftsmanship Conf",
                        "ICC Bengaluru",
                        "conference",
                        (now + timedelta(days=45)).replace(hour=10, minute=0, second=0, microsecond=0),
                        75.0,
                        200,
                    ),
                ]
                for code, name, venue, cat, dt, price, seats in samples:
                    conn.execute(
                        """
                        INSERT INTO events (event_code, name, venue, category, event_datetime, ticket_price, seats_available, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (code, name, venue, cat, to_utc_iso(dt), price, seats, utc_now_iso()),
                    )
