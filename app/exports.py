"""Export shifts as iCalendar (.ics) and CSV.

The .ics output follows RFC 5545 basics: one VEVENT per working shift.
Night shifts that end after midnight roll over to the next calendar day.
Off days are skipped in .ics (they are not events) but kept in CSV.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta

from .validation import time_to_minutes


def _ics_escape(text):
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _event_datetimes(shift):
    """Return (start, end) datetimes for a shift, handling overnight ends."""
    start = datetime.fromisoformat(f"{shift['date']}T{shift['start_time']}")
    end = datetime.fromisoformat(f"{shift['date']}T{shift['end_time']}")
    if time_to_minutes(shift["end_time"]) <= time_to_minutes(shift["start_time"]):
        end += timedelta(days=1)  # e.g. night shift 22:00 -> 06:00 next day
    return start, end


def shifts_to_ics(shifts, now=None):
    """Render shifts as an iCalendar string."""
    stamp = (now or datetime.utcnow()).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ShiftMate//Shift Planner//EN",
        "CALSCALE:GREGORIAN",
    ]
    for shift in shifts:
        if shift["shift_type"] == "off" or not shift.get("start_time"):
            continue
        start, end = _event_datetimes(shift)
        title = f"{shift['shift_type'].capitalize()} shift"
        lines += [
            "BEGIN:VEVENT",
            f"UID:shiftmate-shift-{shift.get('id', shift['date'])}@shiftmate",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{start.strftime('%Y%m%dT%H%M%S')}",
            f"DTEND:{end.strftime('%Y%m%dT%H%M%S')}",
            f"SUMMARY:{_ics_escape(title)}",
        ]
        if shift.get("notes"):
            lines.append(f"DESCRIPTION:{_ics_escape(shift['notes'])}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    # RFC 5545 lines end with CRLF.
    return "\r\n".join(lines) + "\r\n"


def shifts_to_csv(shifts):
    """Render shifts as CSV text with a header row."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "date", "shift_type", "start_time", "end_time", "notes"])
    for shift in shifts:
        writer.writerow(
            [
                shift.get("id", ""),
                shift["date"],
                shift["shift_type"],
                shift.get("start_time") or "",
                shift.get("end_time") or "",
                shift.get("notes", ""),
            ]
        )
    return buffer.getvalue()
