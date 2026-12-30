"""Input validation helpers.

Every public function raises :class:`ValidationError` with a message that is
safe to return to an API client. The HTTP layer maps it to HTTP 400.
"""

from __future__ import annotations

import re
from datetime import date, datetime, time

SHIFT_TYPES = ("morning", "evening", "night", "off")

# Default working hours per shift type. ``off`` has no working hours.
DEFAULT_TIMES = {
    "morning": ("06:00", "14:00"),
    "evening": ("14:00", "22:00"),
    "night": ("22:00", "06:00"),  # ends the next calendar day
    "off": (None, None),
}

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class ValidationError(ValueError):
    """Raised when user-supplied input is invalid."""


def parse_date(value, field="date"):
    """Parse an ISO ``YYYY-MM-DD`` date, returning a ``datetime.date``."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ValidationError(f"{field} must be a valid date in YYYY-MM-DD format")


def parse_time(value, field="time"):
    """Validate an ``HH:MM`` 24-hour time string, returning it normalised."""
    if not isinstance(value, str) or not _TIME_RE.match(value.strip()):
        raise ValidationError(f"{field} must be a time in HH:MM (24-hour) format")
    return value.strip()


def parse_datetime(value, field="datetime"):
    """Parse an ISO datetime such as ``2026-12-30T23:30`` (seconds optional)."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required (ISO datetime, e.g. 2026-12-30T23:30)")
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise ValidationError(f"{field} must be an ISO datetime, e.g. 2026-12-30T23:30")
    # Store naive local wall-clock times; drop any offset for simplicity.
    return parsed.replace(tzinfo=None)


def validate_shift_payload(payload):
    """Validate and normalise a shift create/update payload.

    Returns a dict with keys: date, shift_type, start_time, end_time, notes.
    Missing start/end times fall back to the defaults for the shift type.
    """
    if not isinstance(payload, dict):
        raise ValidationError("request body must be a JSON object")

    shift_date = parse_date(payload.get("date"))

    shift_type = payload.get("shift_type")
    if shift_type not in SHIFT_TYPES:
        raise ValidationError(
            "shift_type must be one of: " + ", ".join(SHIFT_TYPES)
        )

    default_start, default_end = DEFAULT_TIMES[shift_type]
    start_time = payload.get("start_time", default_start)
    end_time = payload.get("end_time", default_end)

    if shift_type == "off":
        # An off day has no working hours, whatever the client sent.
        start_time, end_time = None, None
    else:
        start_time = parse_time(start_time, "start_time")
        end_time = parse_time(end_time, "end_time")
        if start_time == end_time:
            raise ValidationError("start_time and end_time cannot be the same")

    notes = payload.get("notes", "")
    if notes is None:
        notes = ""
    if not isinstance(notes, str):
        raise ValidationError("notes must be a string")
    if len(notes) > 500:
        raise ValidationError("notes must be 500 characters or fewer")

    return {
        "date": shift_date.isoformat(),
        "shift_type": shift_type,
        "start_time": start_time,
        "end_time": end_time,
        "notes": notes.strip(),
    }


def validate_sleep_payload(payload):
    """Validate and normalise a sleep-log payload.

    Returns a dict with ISO ``start_datetime`` / ``end_datetime`` and notes.
    A single sleep entry must be > 0 and <= 24 hours.
    """
    if not isinstance(payload, dict):
        raise ValidationError("request body must be a JSON object")

    start = parse_datetime(payload.get("start_datetime"), "start_datetime")
    end = parse_datetime(payload.get("end_datetime"), "end_datetime")

    if end <= start:
        raise ValidationError("end_datetime must be after start_datetime")
    duration_hours = (end - start).total_seconds() / 3600
    if duration_hours > 24:
        raise ValidationError("a single sleep entry cannot exceed 24 hours")

    notes = payload.get("notes", "") or ""
    if not isinstance(notes, str):
        raise ValidationError("notes must be a string")
    if len(notes) > 500:
        raise ValidationError("notes must be 500 characters or fewer")

    return {
        "start_datetime": start.isoformat(timespec="minutes"),
        "end_datetime": end.isoformat(timespec="minutes"),
        "notes": notes.strip(),
    }


def time_to_minutes(value):
    """Convert an ``HH:MM`` string to minutes since midnight."""
    parsed = time.fromisoformat(parse_time(value))
    return parsed.hour * 60 + parsed.minute
