"""Patient name and Pakistani mobile number validation."""
from __future__ import annotations

import re

# Pakistani mobile: country code +92, then 10 digits starting with 3.
_MOBILE_RE = re.compile(r"^\+923\d{9}$")
_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]*$")


def normalize_phone(raw: str) -> str | None:
    """Normalize a Pakistani mobile number to ``+923XXXXXXXXX``.

    Accepts ``0300 1234567``, ``0300-1234567``, ``+92 300 1234567``,
    ``00923001234567`` and ``923001234567``. Returns ``None`` for
    landlines, short numbers, or anything else.
    """
    if not raw:
        return None
    cleaned = re.sub(r"[\s\-()]", "", raw.strip())
    if cleaned.startswith("0092"):
        cleaned = "+92" + cleaned[4:]
    elif cleaned.startswith("92") and not cleaned.startswith("+"):
        cleaned = "+" + cleaned
    elif cleaned.startswith("03"):
        cleaned = "+92" + cleaned[1:]
    if _MOBILE_RE.match(cleaned):
        return cleaned
    return None


def is_valid_phone(raw: str) -> bool:
    return normalize_phone(raw) is not None


def format_phone_display(normalized: str) -> str:
    """``+923001234567`` -> ``+92 300 1234567`` (input returned as-is if odd)."""
    if _MOBILE_RE.match(normalized or ""):
        return f"+92 {normalized[3:6]} {normalized[6:]}"
    return normalized


def validate_name(raw: str) -> str | None:
    """Return a cleaned patient name, or ``None`` if it looks invalid."""
    if not raw:
        return None
    cleaned = " ".join(raw.strip().split())
    if not (2 <= len(cleaned) <= 60):
        return None
    if not _NAME_RE.match(cleaned):
        return None
    if sum(ch.isalpha() for ch in cleaned) < 2:
        return None
    return cleaned.title()


_YES = {"yes", "yeah", "yep", "ok", "okay", "confirm", "confirmed",
        "haan", "han", "ji", "jee", "theek", "theek hai", "bilkul",
        "sahi", "done"}
_NO = {"no", "nope", "nahi", "nahin", "na", "mat", "cancel", "rehne do"}


def parse_yes_no(text: str) -> bool | None:
    """Parse an English/Roman-Urdu yes/no answer; ``None`` if unclear."""
    cleaned = " ".join(text.strip().lower().strip(".!").split())
    if cleaned in _YES:
        return True
    if cleaned in _NO:
        return False
    return None
