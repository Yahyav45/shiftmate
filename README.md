# 🌙 ShiftMate

**A rotational shift planner + sleep tracker for people who work rotating and night shifts.**

[![CI](https://github.com/Yahyav45/shiftmate/actions/workflows/ci.yml/badge.svg)](https://github.com/Yahyav45/shiftmate/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

**▶ Live demo: https://yahyav45.github.io/shiftmate/** — use it right in your browser, no install. Your data stays in your browser.

Working rotating shifts makes two things hard: knowing what shift you are on next week, and noticing how little you have actually slept. ShiftMate solves both — generate your roster from a repeating pattern, log your sleep, and see your average sleep and sleep debt at a glance.

Built with **Python 3 standard library only** (`http.server` + `sqlite3`). No `pip install`, no database server, no build step — clone and run.

## Features

- **Shift management** — create, view, update and delete morning / evening / night / off shifts with custom times and notes, via a clean dark-mode dashboard or a REST JSON API.
- **Rotation generator** — turn a pattern like `2M-2E-2N-2Off` (2 mornings, 2 evenings, 2 nights, 2 off) into weeks of roster in one click, with optional replace-existing to avoid duplicates.
- **Sleep tracking** — log when you fell asleep and woke up; duration is computed automatically.
- **Sleep insights** — 7-day average sleep and sleep debt against an 8-hour target (short nights add debt, long nights pay it back, floored at zero).
- **Dashboard stats** — next upcoming shift, night shifts this month, and counts per shift type.
- **Calendar export** — download shifts as an `.ics` file (import into Google/Apple Calendar; overnight night shifts roll to the next day correctly) or as CSV.
- **Validation & proper errors** — invalid input returns HTTP 400 with a JSON `{"error": "..."}` message; missing resources return 404.
- **Demo seed data** — `--seed` fills the dashboard with a sample rotation and a week of sleep logs.
- **Tested** — 40 unit/integration tests (`unittest`), run in CI on every push.
- **Docker ready** — `Dockerfile` and `docker-compose.yml` included.

## Screenshots

> _Add screenshots here after first run, e.g. `docs/screenshot-dashboard.png`._
>
> ![Dashboard](docs/screenshot-dashboard.png)

## Quick start

```bash
git clone https://github.com/Yahyav45/shiftmate.git
cd shiftmate
python3 main.py --seed
```

Then open <http://127.0.0.1:8000>.

Options:

```bash
python3 main.py --help
python3 main.py --port 9000 --host 0.0.0.0   # custom host/port
python3 main.py --db my-shifts.db            # custom SQLite file
```

The database is a single SQLite file (`shiftmate.db` by default, created automatically, git-ignored).

### Docker

```bash
docker compose up --build
# open http://127.0.0.1:8000
```

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Web dashboard |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/shifts` | List shifts (`?month=YYYY-MM`, `?from=YYYY-MM-DD&to=YYYY-MM-DD`) |
| `POST` | `/api/shifts` | Create a shift |
| `GET` | `/api/shifts/<id>` | Get one shift |
| `PUT` | `/api/shifts/<id>` | Update a shift |
| `DELETE` | `/api/shifts/<id>` | Delete a shift |
| `POST` | `/api/rotation/generate` | Generate a rotation from a pattern |
| `GET` | `/api/sleep` | List sleep logs (with computed duration) |
| `POST` | `/api/sleep` | Log sleep |
| `DELETE` | `/api/sleep/<id>` | Delete a sleep log |
| `GET` | `/api/stats` | Dashboard statistics |
| `GET` | `/api/export/ics` | Download shifts as iCalendar |
| `GET` | `/api/export/csv` | Download shifts as CSV |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/rotation/generate \
  -H "Content-Type: application/json" \
  -d '{"pattern": "2M-2E-2N-2Off", "start_date": "2027-01-04", "weeks": 4}'
```

```bash
curl -X POST http://127.0.0.1:8000/api/sleep \
  -H "Content-Type: application/json" \
  -d '{"start_datetime": "2027-01-04T23:30", "end_datetime": "2027-01-05T06:30"}'
```

Default shift times (overridable per shift): morning 06:00–14:00, evening 14:00–22:00, night 22:00–06:00.

## Architecture

```
shiftmate/
├── main.py                  # CLI entry point (--host/--port/--db/--seed)
├── app/
│   ├── server.py            # HTTP layer: routing, JSON, status codes
│   ├── services.py          # Business logic: CRUD + dashboard stats
│   ├── rotation.py          # Pattern parsing ("2M-2E-2N-2Off") + generation
│   ├── sleep.py             # Duration / average / sleep-debt math
│   ├── exports.py           # iCalendar (.ics) and CSV generation
│   ├── validation.py        # Input validation (raises ValidationError → 400)
│   ├── db.py                # SQLite connection + schema
│   ├── seed.py              # Demo data
│   └── static/              # Dashboard (index.html, style.css, app.js)
├── tests/                   # unittest suite (rotation, sleep, CRUD, exports, API)
├── docs/INTERVIEW_NOTES.md  # Design decisions & talking points
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

The layering is deliberate: `server.py` only speaks HTTP, `services.py` holds the logic, and pure modules (`rotation`, `sleep`, `exports`) have no I/O at all — which is why most of the test suite needs no server and no database.

## Roadmap

- [ ] User accounts / multi-user support
- [ ] Shift-swap requests and reminders (email/push)
- [ ] Monthly calendar view in the dashboard
- [ ] Sleep trend charts
- [ ] PWA support for installing on a phone
- [ ] Optional Django/Flask + PostgreSQL version for larger deployments

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT © Yahya VK — see [LICENSE](LICENSE).
