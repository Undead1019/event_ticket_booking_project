# Test Report — Event Ticket Booking System

## Summary

- **Test Runner:** `pytest 9.0.2` with `pytest-cov 7.1.0`
- **Database Mode:** File-backed SQLite (`tmp_path/test_event_booking.db`, persistent on disk per test)
- **Result:** **15 / 15 tests passed (100%)** in `6.32s`
- **Code Coverage:** **97%** (`492` statements, `13` missed)
- **Frontend Build Check:** `tsc -b && vite build` passed with zero TypeScript or bundler errors (`3.78s`)

---

## Automated Test Suite Results

| Test File | Test Case | Status | Verified Behavior |
| :--- | :--- | :--- | :--- |
| `test_auth.py` | `test_user_can_register_and_login` | PASSED | Registers user, returns JWT, logs in with bearer token |
| `test_auth.py` | `test_duplicate_email_registration_is_rejected` | PASSED | Rejects duplicate email with HTTP 409 |
| `test_auth.py` | `test_invalid_login_credentials_rejected` | PASSED | Rejects wrong password with HTTP 401 |
| `test_auth.py` | `test_admin_registration_with_secret_and_protected_me_endpoint` | PASSED | Enforces JWT on `/api/auth/me`, validates admin invite code |
| `test_events.py` | `test_events_require_authentication` | PASSED | Blocks unauthenticated access to `/api/events*` (HTTP 401) |
| `test_events.py` | `test_admin_can_create_update_delete_event_but_user_cannot` | PASSED | Enforces Admin-only mutations (HTTP 403 for standard user) |
| `test_events.py` | `test_duplicate_event_code_rejected_on_create_and_update` | PASSED | Rejects duplicate `event_code` on create & update (HTTP 409) |
| `test_events.py` | `test_upcoming_list_excludes_past_and_search_filters_work` | PASSED | Filters past events, supports category/price/venue/date search |
| `test_bookings.py` | `test_book_tickets_decrements_seats_and_snapshots_price` | PASSED | Decrements seats atomically & snapshots price at booking time |
| `test_bookings.py` | `test_invalid_ticket_counts_and_overselling_rejected_without_changing_seats` | PASSED | Rejects `0`, `-2`, `1.5`, overselling without altering seats |
| `test_bookings.py` | `test_past_event_cannot_be_booked` | PASSED | Rejects booking for past events (HTTP 400) |
| `test_bookings.py` | `test_admin_add_seats_and_rbacs` | PASSED | Admin adds seats; non-admin blocked (HTTP 403) |
| `test_bookings.py` | `test_cancellation_rules_ownership_double_cancel_and_started_event` | PASSED | Enforces owner-only cancel, seat restoration, no double-cancel, no post-start cancel |
| `test_edge_cases.py` | `test_not_found_and_validation_edge_cases` | PASSED | Verifies 404 responses and invalid ISO datetime handling |
| `test_edge_cases.py` | `test_search_keyword_include_past_and_seeded_database` | PASSED | Verifies seeded admin, 6 sample events, `q` search, `include_past=true` |

---

## Coverage Breakdown (`pytest --cov=app --cov-report=term-missing`)

```text
Name                              Stmts   Miss  Cover   Missing
---------------------------------------------------------------
backend\app\__init__.py               0      0   100%
backend\app\config.py                16      0   100%
backend\app\database.py              49      1    98%   28
backend\app\exceptions.py            16      0   100%
backend\app\main.py                  42      2    95%   29-34
backend\app\routers\__init__.py       0      0   100%
backend\app\routers\bookings.py      19      0   100%
backend\app\routers\events.py        22      0   100%
backend\app\schemas.py               91      2    98%   19, 84
backend\app\security.py              47      3    94%   46-47, 72
backend\app\services.py             190      5    97%   219, 221, 225, 231, 294
---------------------------------------------------------------
TOTAL                               492     13    97%
============================= 15 passed in 6.32s ==============================
```
