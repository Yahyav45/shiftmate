"""Sleep duration, average and sleep-debt calculations.

Sleep debt model (deliberately simple and explainable):
for each logged night, ``debt += target - duration``. A short night adds
debt, a long night pays some back. The reported debt is floored at zero,
so one very long sleep cannot bank unlimited credit.
"""

from __future__ import annotations

from datetime import datetime, timedelta

TARGET_HOURS = 8.0


def _as_datetime(value):
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def sleep_duration_hours(start, end):
    """Duration in hours between two ISO datetimes (or datetime objects)."""
    delta = _as_datetime(end) - _as_datetime(start)
    return round(delta.total_seconds() / 3600, 2)


def summarise_sleep(logs, reference_date=None, target_hours=TARGET_HOURS):
    """Summarise sleep logs from the last 7 days.

    ``logs`` is an iterable of dicts with ``start_datetime`` /
    ``end_datetime``. ``reference_date`` (a ``date``) defaults to today;
    tests pass a fixed date so results are deterministic.

    Returns a dict: entries, total_hours, average_hours (per entry),
    sleep_debt_hours, target_hours, window_days.
    """
    if reference_date is None:
        reference_date = datetime.now().date()
    window_start = reference_date - timedelta(days=6)  # today + previous 6

    durations = []
    for log in logs:
        # A night's sleep "belongs" to the day you woke up, so the
        # 7-day window is based on the end (wake-up) date.
        end = _as_datetime(log["end_datetime"])
        if window_start <= end.date() <= reference_date:
            durations.append(sleep_duration_hours(log["start_datetime"], end))

    total = round(sum(durations), 2)
    average = round(total / len(durations), 2) if durations else 0.0
    debt = round(max(0.0, sum(target_hours - d for d in durations)), 2)

    return {
        "entries": len(durations),
        "total_hours": total,
        "average_hours": average,
        "sleep_debt_hours": debt,
        "target_hours": target_hours,
        "window_days": 7,
    }
