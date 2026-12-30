"""Business logic layer: shift / sleep CRUD and dashboard statistics.

The HTTP layer (server.py) stays thin: it parses requests, calls these
functions, and serialises results. Keeping logic here makes it unit
testable without starting a server.
"""

from __future__ import annotations

from datetime import date

from .rotation import generate_rotation
from .sleep import sleep_duration_hours, summarise_sleep
from .validation import (
    SHIFT_TYPES,
    ValidationError,
    parse_date,
    validate_shift_payload,
    validate_sleep_payload,
)


def _row_to_dict(row):
    return dict(row) if row is not None else None


# ---------------------------------------------------------------- shifts

def create_shift(conn, payload):
    data = validate_shift_payload(payload)
    cursor = conn.execute(
        "INSERT INTO shifts (date, shift_type, start_time, end_time, notes) "
        "VALUES (?, ?, ?, ?, ?)",
        (data["date"], data["shift_type"], data["start_time"],
         data["end_time"], data["notes"]),
    )
    conn.commit()
    return get_shift(conn, cursor.lastrowid)


def get_shift(conn, shift_id):
    row = conn.execute("SELECT * FROM shifts WHERE id = ?", (shift_id,)).fetchone()
    return _row_to_dict(row)


def list_shifts(conn, month=None, date_from=None, date_to=None):
    """List shifts ordered by date, optionally filtered.

    ``month`` is ``YYYY-MM``; ``date_from`` / ``date_to`` are ISO dates.
    """
    query = "SELECT * FROM shifts"
    clauses, params = [], []
    if month:
        if len(month) != 7 or month[4] != "-":
            raise ValidationError("month must be in YYYY-MM format")
        # Validate it is a real month, e.g. reject 2026-13.
        parse_date(month + "-01", "month")
        clauses.append("substr(date, 1, 7) = ?")
        params.append(month)
    if date_from:
        clauses.append("date >= ?")
        params.append(parse_date(date_from, "from").isoformat())
    if date_to:
        clauses.append("date <= ?")
        params.append(parse_date(date_to, "to").isoformat())
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY date ASC, id ASC"
    return [dict(r) for r in conn.execute(query, params).fetchall()]


def update_shift(conn, shift_id, payload):
    if get_shift(conn, shift_id) is None:
        return None
    data = validate_shift_payload(payload)
    conn.execute(
        "UPDATE shifts SET date = ?, shift_type = ?, start_time = ?, "
        "end_time = ?, notes = ? WHERE id = ?",
        (data["date"], data["shift_type"], data["start_time"],
         data["end_time"], data["notes"], shift_id),
    )
    conn.commit()
    return get_shift(conn, shift_id)


def delete_shift(conn, shift_id):
    cursor = conn.execute("DELETE FROM shifts WHERE id = ?", (shift_id,))
    conn.commit()
    return cursor.rowcount > 0


def generate_and_store_rotation(conn, payload):
    """Generate a rotation and insert it.

    With ``replace_existing: true``, shifts already stored inside the
    generated date range are deleted first, so regenerating a roster
    does not create duplicates.
    """
    if not isinstance(payload, dict):
        raise ValidationError("request body must be a JSON object")
    shifts = generate_rotation(
        payload.get("pattern"), payload.get("start_date"), payload.get("weeks")
    )
    if payload.get("replace_existing"):
        conn.execute(
            "DELETE FROM shifts WHERE date BETWEEN ? AND ?",
            (shifts[0]["date"], shifts[-1]["date"]),
        )
    conn.executemany(
        "INSERT INTO shifts (date, shift_type, start_time, end_time, notes) "
        "VALUES (?, ?, ?, ?, ?)",
        [(s["date"], s["shift_type"], s["start_time"], s["end_time"], s["notes"])
         for s in shifts],
    )
    conn.commit()
    return list_shifts(conn, date_from=shifts[0]["date"], date_to=shifts[-1]["date"])


# ----------------------------------------------------------------- sleep

def create_sleep_log(conn, payload):
    data = validate_sleep_payload(payload)
    cursor = conn.execute(
        "INSERT INTO sleep_logs (start_datetime, end_datetime, notes) VALUES (?, ?, ?)",
        (data["start_datetime"], data["end_datetime"], data["notes"]),
    )
    conn.commit()
    return get_sleep_log(conn, cursor.lastrowid)


def get_sleep_log(conn, log_id):
    row = conn.execute(
        "SELECT * FROM sleep_logs WHERE id = ?", (log_id,)
    ).fetchone()
    if row is None:
        return None
    log = dict(row)
    log["duration_hours"] = sleep_duration_hours(
        log["start_datetime"], log["end_datetime"]
    )
    return log


def list_sleep_logs(conn, limit=50):
    rows = conn.execute(
        "SELECT * FROM sleep_logs ORDER BY start_datetime DESC LIMIT ?",
        (limit,),
    ).fetchall()
    logs = []
    for row in rows:
        log = dict(row)
        log["duration_hours"] = sleep_duration_hours(
            log["start_datetime"], log["end_datetime"]
        )
        logs.append(log)
    return logs


def delete_sleep_log(conn, log_id):
    cursor = conn.execute("DELETE FROM sleep_logs WHERE id = ?", (log_id,))
    conn.commit()
    return cursor.rowcount > 0


# ----------------------------------------------------------------- stats

def dashboard_stats(conn, today=None):
    """Aggregate stats for the dashboard.

    ``today`` is injectable so tests are deterministic.
    """
    today = today or date.today()
    month = today.strftime("%Y-%m")

    counts = {shift_type: 0 for shift_type in SHIFT_TYPES}
    for row in conn.execute(
        "SELECT shift_type, COUNT(*) AS n FROM shifts "
        "WHERE substr(date, 1, 7) = ? GROUP BY shift_type",
        (month,),
    ):
        counts[row["shift_type"]] = row["n"]

    next_row = conn.execute(
        "SELECT * FROM shifts WHERE date >= ? AND shift_type != 'off' "
        "ORDER BY date ASC, start_time ASC LIMIT 1",
        (today.isoformat(),),
    ).fetchone()

    all_sleep = [dict(r) for r in conn.execute("SELECT * FROM sleep_logs").fetchall()]
    sleep_summary = summarise_sleep(all_sleep, reference_date=today)

    return {
        "month": month,
        "counts_by_type": counts,
        "night_shifts_this_month": counts["night"],
        "total_shifts_this_month": sum(counts.values()),
        "next_shift": _row_to_dict(next_row),
        "sleep_last_7_days": sleep_summary,
    }
