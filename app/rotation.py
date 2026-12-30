"""Rotational shift pattern parsing and generation.

A pattern such as ``2M-2E-2N-2Off`` means: 2 morning shifts, 2 evening,
2 night, 2 days off, then repeat. Single letters and full names both work,
e.g. ``2-morning, 2-night, 3-off``.
"""

from __future__ import annotations

import re
from datetime import timedelta

from .validation import DEFAULT_TIMES, ValidationError, parse_date

_ALIASES = {
    "m": "morning",
    "morning": "morning",
    "e": "evening",
    "evening": "evening",
    "n": "night",
    "night": "night",
    "o": "off",
    "off": "off",
}

# One block: optional count followed by a shift name, e.g. "2M", "3Off", "N".
_BLOCK_RE = re.compile(r"^(\d*)\s*[- ]?\s*([a-zA-Z]+)$")


def parse_pattern(pattern):
    """Parse a pattern string into a flat list of shift types (one cycle).

    >>> parse_pattern("2M-2E-2N-2Off")
    ['morning', 'morning', 'evening', 'evening', 'night', 'night', 'off', 'off']
    """
    if not isinstance(pattern, str) or not pattern.strip():
        raise ValidationError("pattern is required, e.g. '2M-2E-2N-2Off'")

    # Split on commas, whitespace or hyphens. A bare count token ("2" from
    # "2-morning") is merged with the name that follows it.
    tokens = [t for t in re.split(r"[,\s-]+", pattern.strip()) if t]
    blocks = []
    pending_count = ""
    for token in tokens:
        if token.isdigit():
            pending_count = token
            continue
        blocks.append(pending_count + token)
        pending_count = ""
    if pending_count:
        raise ValidationError("pattern ends with a count but no shift name")

    cycle = []
    for block in blocks:
        match = _BLOCK_RE.match(block)
        if not match:
            raise ValidationError(f"could not parse pattern block: {block!r}")
        count_text, name = match.groups()
        shift_type = _ALIASES.get(name.lower())
        if shift_type is None:
            raise ValidationError(
                f"unknown shift in pattern: {name!r} "
                "(use M/morning, E/evening, N/night, Off/off)"
            )
        count = int(count_text) if count_text else 1
        if count < 1 or count > 31:
            raise ValidationError("each pattern block count must be between 1 and 31")
        cycle.extend([shift_type] * count)

    if not cycle:
        raise ValidationError("pattern produced no shifts")
    if len(cycle) > 62:
        raise ValidationError("pattern cycle is too long (max 62 days)")
    return cycle


def generate_rotation(pattern, start_date, weeks):
    """Generate shift dicts for ``weeks`` weeks starting at ``start_date``.

    Returns a list of dicts ready to insert (date, shift_type,
    start_time, end_time, notes). The pattern repeats until the requested
    number of days (``weeks * 7``) is filled.
    """
    cycle = parse_pattern(pattern)
    first_day = parse_date(start_date, "start_date") if isinstance(start_date, str) else start_date

    if isinstance(weeks, bool) or not isinstance(weeks, int):
        raise ValidationError("weeks must be an integer")
    if weeks < 1 or weeks > 52:
        raise ValidationError("weeks must be between 1 and 52")

    shifts = []
    for offset in range(weeks * 7):
        shift_type = cycle[offset % len(cycle)]
        start_time, end_time = DEFAULT_TIMES[shift_type]
        shifts.append(
            {
                "date": (first_day + timedelta(days=offset)).isoformat(),
                "shift_type": shift_type,
                "start_time": start_time,
                "end_time": end_time,
                "notes": "",
            }
        )
    return shifts
