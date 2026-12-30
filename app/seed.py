"""Demo seed data so the dashboard is not empty on first run.

Usage: ``python main.py --seed`` (only seeds when the shifts table is
empty, so it is safe to run repeatedly).
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from . import services


def seed_demo_data(conn, today=None):
    """Insert a sample rotation and a week of sleep logs. Returns counts."""
    today = today or date.today()
    existing = conn.execute("SELECT COUNT(*) AS n FROM shifts").fetchone()["n"]
    if existing:
        return {"shifts": 0, "sleep_logs": 0, "skipped": True}

    # Start the pattern a few days back so "next shift" and this month's
    # counts both have something to show.
    start = today - timedelta(days=3)
    shifts = services.generate_and_store_rotation(
        conn,
        {"pattern": "2M-2E-2N-2Off", "start_date": start.isoformat(), "weeks": 4},
    )

    # Plausible sleep for the last 7 nights, shorter after night shifts.
    durations = [7.5, 7.0, 6.0, 5.5, 8.0, 7.25, 6.5]
    for days_ago, hours in enumerate(reversed(durations)):
        wake_day = today - timedelta(days=days_ago)
        wake = datetime.combine(wake_day, time(7, 0))
        fell_asleep = wake - timedelta(hours=hours)
        services.create_sleep_log(
            conn,
            {
                "start_datetime": fell_asleep.isoformat(timespec="minutes"),
                "end_datetime": wake.isoformat(timespec="minutes"),
                "notes": "Seed data",
            },
        )

    return {"shifts": len(shifts), "sleep_logs": len(durations), "skipped": False}
