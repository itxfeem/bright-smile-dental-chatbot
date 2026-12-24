"""Appointment slot generation. The clinic is closed on Sundays."""
from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta

# Hourly slots, Monday-Saturday, with a 1-2 PM lunch break.
SLOT_TIMES: tuple[time, ...] = (
    time(10, 0), time(11, 0), time(12, 0),
    time(14, 0), time(15, 0), time(16, 0),
    time(17, 0), time(18, 0), time(19, 0),
)

SUNDAY = 6  # date.weekday(): Monday=0 ... Sunday=6


def is_open_day(day: date) -> bool:
    return day.weekday() != SUNDAY


def slots_for_date(day: date, booked: set[time] | None = None,
                   now: datetime | None = None) -> list[time]:
    """Free slots on *day*; empty on Sundays, past days, or when full."""
    if not is_open_day(day):
        return []
    booked = booked or set()
    result = []
    for slot in SLOT_TIMES:
        if slot in booked:
            continue
        if now is not None:
            if day < now.date():
                return []
            if day == now.date() and slot <= now.time():
                continue
        result.append(slot)
    return result


def next_open_days(start: date, count: int = 3,
                   now: datetime | None = None,
                   booked_by_day: dict[date, set[time]] | None = None,
                   ) -> list[date]:
    """Next *count* open days (skipping Sundays) that still have a slot.

    Includes *start* itself when it is open and has free slots.
    """
    booked_by_day = booked_by_day or {}
    days: list[date] = []
    cursor = start
    # Bounded scan: even a fully-booked fortnight terminates quickly.
    for _ in range(60):
        if len(days) >= count:
            break
        if is_open_day(cursor) and slots_for_date(
                cursor, booked_by_day.get(cursor), now):
            days.append(cursor)
        cursor += timedelta(days=1)
    return days


def format_time(slot: time) -> str:
    return slot.strftime("%I:%M %p").lstrip("0")


def format_date(day: date) -> str:
    return day.strftime("%A, %d %B %Y")


_WEEKDAYS = {
    "monday": 0, "pir": 0, "peer": 0,
    "tuesday": 1, "mangal": 1,
    "wednesday": 2, "budh": 2,
    "thursday": 3, "jumerat": 3, "jumeraat": 3,
    "friday": 4, "juma": 4, "jumma": 4,
    "saturday": 5, "hafta": 5,
    "sunday": 6, "itwaar": 6, "itwar": 6,
}


def parse_date_input(text: str, today: date) -> date | None:
    """Parse ISO / DD/MM/YYYY / today / tomorrow / kal / weekday names."""
    cleaned = text.strip().lower()
    if cleaned in {"today", "aaj"}:
        return today
    if cleaned in {"tomorrow", "kal"}:
        return today + timedelta(days=1)
    if cleaned in {"day after tomorrow", "parso", "parson"}:
        return today + timedelta(days=2)
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            pass
    if cleaned in _WEEKDAYS:
        # Next occurrence strictly after today (avoids past slots today).
        delta = (_WEEKDAYS[cleaned] - today.weekday()) % 7 or 7
        return today + timedelta(days=delta)
    return None


def parse_time_input(text: str, available: list[time]) -> time | None:
    """Parse a 1-based index, ``3pm``, ``3:00 pm``, ``15:00`` or ``3 baje``."""
    cleaned = text.strip().lower()
    if cleaned.isdigit():
        index = int(cleaned)
        if 1 <= index <= len(available):
            return available[index - 1]
        return None
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje)?", cleaned)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    suffix = match.group(3)
    if suffix == "pm" and hour < 12:
        hour += 12
    elif suffix == "am" and hour == 12:
        hour = 0
    elif suffix == "baje":
        # Clinic hours: 10-12 are morning, 1-8 are afternoon/evening.
        if 1 <= hour <= 8:
            hour += 12
    elif suffix is None and 1 <= hour <= 8:
        # A bare "3" was handled as an index above; "3:00" means 3 PM here.
        hour += 12
    try:
        wanted = time(hour, minute)
    except ValueError:
        return None
    return wanted if wanted in available else None
