# ShiftMate — Interview Notes

Talking points for explaining this project. The story: *"I work rotational
shifts including nights, so I built the tool I actually needed — a roster
generator plus a sleep tracker — and I deliberately built it with zero
dependencies so it runs anywhere."*

## Design decisions (and why)

1. **Python standard library only (`http.server` + `sqlite3`)**
   - Zero `pip install` friction; anyone can clone and run it.
   - Shows I understand what frameworks like Django/Flask do under the
     hood: routing, request parsing, JSON responses, status codes.
   - Trade-off: no auth, no ORM, manual routing — fine for a single-user
     tool, and the layered design means swapping in Flask/Django later
     only touches `app/server.py`.

2. **Layered architecture**
   - `server.py` = HTTP only (parse request → call service → JSON out).
   - `services.py` = business logic + CRUD + stats.
   - `rotation.py`, `sleep.py`, `exports.py` = pure functions, no I/O.
   - `validation.py` = all input checks; raises `ValidationError`, which
     the server maps to HTTP 400. Missing rows → 404, created → 201.
   - Payoff: most tests need no server and no database; logic is reusable
     from a CLI, a Flutter app backend, etc.

3. **SQLite, one file**
   - Right-sized for a personal tool; schema created on startup
     (`CREATE TABLE IF NOT EXISTS`), indexes on `shifts(date)` and
     `sleep_logs(start_datetime)`.
   - Parameterised queries everywhere (`?` placeholders) — no SQL
     injection. Mention this if asked about security.
   - `check_same_thread=False` because `ThreadingHTTPServer` handles
     requests on worker threads.

4. **Rotation pattern DSL**: `2M-2E-2N-2Off`
   - Parsed with a small regex/tokeniser into a flat cycle list, then
     repeated with modulo arithmetic: `cycle[offset % len(cycle)]`.
   - Also accepts `2-morning, 1-night, 3-off`. Counts and cycle length
     are bounded (1–31 per block, ≤62-day cycle, 1–52 weeks) so bad
     input fails fast with a clear error.
   - `replace_existing` deletes the target date range first, so
     regenerating a roster never duplicates rows.

5. **Sleep-debt model (simple and explainable)**
   - Per logged night: `debt += 8h − duration`. Short nights add debt,
     long nights repay it, total floored at 0 (you can't "bank" sleep).
   - Window is the last 7 days. Average is per logged entry.
   - Honest limitation: it's a heuristic, not medical advice; unlogged
     nights don't count.

6. **Overnight handling — the classic edge case**
   - Night shift 22:00–06:00: end ≤ start ⇒ end is next calendar day.
     Handled in `exports._event_datetimes` for `.ics`, and sleep logs
     store full datetimes (not just times) so crossing midnight is
     naturally correct.

7. **iCalendar export** follows RFC 5545 basics: `VEVENT` per working
   shift (off days skipped), CRLF line endings, escaped commas/semicolons
   in notes, stable `UID`s.

8. **Security basics present**: parameterised SQL, request-body size cap
   (64 KB), static-file path-traversal guard (`os.path.basename`),
   output escaping in the dashboard JS (`esc()` before `innerHTML`).
   **Not present** (say so honestly): authentication — it's a local,
   single-user app; adding accounts is on the roadmap.

## Likely questions & short answers

- **"Why not Django?"** — I know Django; here I wanted to show the
  fundamentals and keep setup at zero. The service layer is framework-
  agnostic, so porting is mostly rewriting `server.py`. For multi-user
  with auth I'd reach for Django + PostgreSQL.
- **"How do you test it?"** — 40 `unittest` tests: pure-function tests
  (rotation parsing, sleep math, ICS/CSV), CRUD tests against an
  in-memory SQLite DB, and API tests against a real server on an
  ephemeral port. CI runs them on Python 3.11/3.12 on every push.
  Dates are injected (`today=` / `reference_date=`) so tests are
  deterministic instead of depending on the real clock.
- **"What happens with invalid input?"** — Validation layer rejects it
  before it reaches the DB: bad dates, unknown shift types, equal
  start/end, sleep > 24h or end ≤ start, oversized bodies, malformed
  JSON → HTTP 400 with `{"error": "..."}`.
- **"How would you scale this?"** — Add auth + a `user_id` column, move
  to PostgreSQL, put the API behind a proper WSGI/ASGI server
  (gunicorn/uvicorn), add pagination to list endpoints, cache stats.
  The current design's bottleneck is the single SQLite file and the
  single shared connection.
- **"Hardest bug / trickiest part?"** — Overnight time arithmetic:
  night shifts and sleep both cross midnight, so times alone aren't
  enough — shifts need the "end ≤ start ⇒ next day" rule and sleep
  needs full datetimes. Also making "this month" / "last 7 days" stats
  testable by injecting the reference date.
- **"What would you build next?"** — Calendar month view, reminders
  before night shifts, sleep trend charts, PWA install, shift-swap
  requests. (Matches the README roadmap.)

## Numbers to remember

- ~40 tests, all passing; zero third-party dependencies.
- Endpoints: shifts CRUD, rotation generate, sleep CRUD, stats,
  ICS/CSV export, health check.
- Default times: morning 06–14, evening 14–22, night 22–06.
