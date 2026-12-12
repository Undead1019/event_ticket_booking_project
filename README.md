# StagePass — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built using **Test-Driven Development (Red-Green-Refactor)** with a **FastAPI + SQLite** backend and a **React + TypeScript + Tailwind CSS** single-page application.

---

## Features & Architecture

### Backend (`backend/`)
- **Framework & Persistence:** Python, FastAPI, Pydantic v2, and persistent file-backed **SQLite** (`event_booking.db`) with foreign-key constraints and atomic seat-inventory updates.
- **Authentication & RBAC:** Argon2 password hashing (`argon2-cffi`) and JWT bearer tokens (`PyJWT`) supporting standard users (`user`) and administrators (`admin`).
- **Clean Architecture (SOLID):**
  - `app/main.py` — Application factory, CORS, lifespan initialization, and domain exception mapping.
  - `app/routers/` — Thin HTTP route controllers (`events.py`, `bookings.py`).
  - `app/services.py` — `AuthService`, `EventService`, and `BookingService` encapsulating business rules.
  - `app/database.py` — SQLite connection management, schema initialization, and default seeding.
  - `app/security.py` — Password hashing, JWT creation/verification, and `get_current_user` / `require_admin` dependencies.

### Implemented API Endpoints
- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- **Events (Protected):**
  - `POST /api/events` *(Admin only)*
  - `GET /api/events` *(Upcoming events; supports `include_past=true` for admin inventory)*
  - `GET /api/events/search` *(Search by keyword `q`, `name`, `venue`, `category`, `start_date`/`end_date`, `min_price`/`max_price`)*
  - `PUT /api/events/:id` *(Admin only)*
  - `DELETE /api/events/:id` *(Admin only)*
- **Bookings (Protected):**
  - `POST /api/events/:id/book` *(Atomic seat decrement, price snapshot at booking time, past-event & oversell guards)*
  - `POST /api/events/:id/add-seats` *(Admin only)*
  - `GET /api/bookings/me` *(Logged-in user's bookings with event metadata)*
  - `POST /api/bookings/:id/cancel` *(Owner-only, pre-event start, prevents double cancellation, restores seats)*

### Frontend (`frontend/`)
- **Tech Stack:** React 19, TypeScript, Vite, Tailwind CSS v4, and Lucide icons.
- **Capabilities:**
  - User registration & sign-in forms (with optional Admin Invite Code and one-click seeded Admin demo login).
  - Upcoming Events dashboard with search & multi-filter controls (keyword, category, date range, price range).
  - Interactive Ticket Booking modal with live total price calculation; `"Book"` button automatically disables when sold out or started.
  - `"My Bookings"` page with booking status badges and `"Cancel"` action for eligible bookings.
  - Admin Panel to create, edit, and delete events, plus add seats to existing events.

---

## Screenshots

### 1. Authentication (Login & Registration)
![Authentication Screen](docs/screenshots/01-auth-login.png)

### 2. Upcoming Events Dashboard & Filters
![Upcoming Events Dashboard](docs/screenshots/02-upcoming-events.png)

### 3. My Bookings & Cancellation
![My Bookings View](docs/screenshots/03-my-bookings.png)

### 4. Admin Panel (Event CRUD & Seat Management)
![Admin Panel](docs/screenshots/04-admin-panel.png)

---

## Local Setup & Running

### Prerequisites
- Python 3.11+ (tested on Python 3.14)
- Node.js 20+ and npm

### 1. Backend Setup & Run
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Default Seeded Admin:** `admin@eventbook.com` / `Admin123!`
- **Admin Registration Invite Code:** `INCUBYTE-ADMIN-2026` (configurable via `ADMIN_SECRET` env var)

### 2. Frontend Setup & Run
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser (Vite proxies `/api/*` requests to `http://127.0.0.1:8000`).

*(On Windows, you can also run `./start.ps1` from the project root to start both servers.)*

---

## Test Report

Run the backend TDD test suite with coverage:
```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v --cov=app --cov-report=term-missing
```

- **Backend Result:** `15 passed in 6.32s` — **97% total statement coverage** across `app/`.
- **Frontend Build:** `npm run build` (`tsc -b && vite build`) succeeded with 0 errors.
- See [TEST_REPORT.md](TEST_REPORT.md) for the full test-by-test breakdown and coverage table.

---

## My AI Usage

### AI Tools Used
- **Google Antigravity (Gemini):** Used as an interactive pair-programming and engineering assistant inside the workspace.

### How AI Was Used
- **TDD Workflow (Red-Green-Refactor):** I used the AI assistant to draft failing test cases first (`test_auth.py`, `test_events.py`, `test_bookings.py`) before implementing each backend slice, verifying Red failures and Green passes before committing.
- **Architecture & Refactoring:** After getting all core tests green, I used the assistant to refactor SQL and business validation out of FastAPI route handlers into dedicated SOLID service classes (`AuthService`, `EventService`, `BookingService`) in `backend/app/services.py` and verify edge-case coverage.
- **Frontend Scaffolding & Verification:** I used the assistant to build the React + TypeScript + Tailwind CSS SPA components (`AuthView`, `EventsDashboard`, `MyBookingsView`, `AdminPanel`) and run headless Chrome CDP verification to capture live UI screenshots.

### Reflection on Workflow Impact
- Following strict Red-Green-Refactor commits with an AI assistant kept each slice focused and prevented business-rule regressions (such as price snapshotting, atomic seat decrements, and double-cancellation prevention).
- Every AI-generated block was verified directly against `pytest` and a live full-stack browser run, while keeping full transparency via commit `Co-authored-by` trailers and the raw unedited session transcript in `prompts/`.
