"""Keyword intent detection for English and Roman Urdu messages."""
from __future__ import annotations

import re

GREETING = "greeting"
BOOKING = "booking"
PRICE = "price"
TREATMENTS = "treatments"
HOURS = "hours"
INSURANCE = "insurance"
EMERGENCY = "emergency"
LOCATION = "location"
CANCEL = "cancel"
REMINDER = "reminder"
THANKS = "thanks"
BYE = "bye"
FALLBACK = "fallback"

FAQ_INTENTS = {PRICE, TREATMENTS, HOURS, INSURANCE, EMERGENCY, LOCATION}

_URDU_MARKERS = {
    "mujhe", "chahiye", "kitna", "kitne", "kitni", "kab", "kahan",
    "daant", "daanton", "dard", "safai", "bharai", "shukriya", "salaam",
    "assalam", "aoa", "haan", "nahi", "theek", "baje", "kal", "aaj",
    "lena", "leni", "karwana", "karwani", "hai", "hain", "kya", "mera",
    "meri", "aap", "timing", "khulta", "band",
}
_ENGLISH_MARKERS = {
    "hello", "hi", "please", "thanks", "thank", "price", "cost",
    "book", "booking", "appointment", "when", "where", "open",
    "insurance", "emergency", "yes", "no", "tomorrow", "today",
}

_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    # Order matters: emergencies and explicit actions first, then
    # price questions before booking ("safai kitne ki hai?" is a price
    # question even though it names a treatment).
    (EMERGENCY, ("emergency", "severe pain", "tez dard", "bohat dard",
                 "swelling", "soojan", "bleeding", "khoon", "broken tooth",
                 "daant toot", "abscess", "pus", "fever with tooth")),
    (CANCEL, ("cancel", "mansookh", "cancel kar")),
    (REMINDER, ("reminder", "yaad dehani", "yaad dilana")),
    (INSURANCE, ("insurance", "panel", "sehat card", "claim")),
    (HOURS, ("hours", "timing", "timings", "open", "close", "khulta",
             "band hota", "kab khul", "working hours")),
    (LOCATION, ("location", "address", "kahan hai", "where are you",
                "map", "parking")),
    (PRICE, ("price", "cost", "charges", "fee", "kitna", "kitne",
             "kitni", "rate", "paisay", "paise")),
    (BOOKING, ("book", "booking", "appointment", "appointement",
               "slot", "visit karna", "aana hai", "milna hai",
               "checkup karwana", "ilaaj karwana")),
    (TREATMENTS, ("treatments", "services", "ilaaj", "kya kya hota",
                  "options", "menu")),
    (GREETING, ("hello", "hi", "hey", "salaam", "assalam", "aoa",
                "good morning", "good evening", "salam")),
    (THANKS, ("thanks", "thank you", "shukriya", "jazakallah")),
    (BYE, ("bye", "allah hafiz", "khuda hafiz", "goodbye")),
]

_REFERENCE_RE = re.compile(r"\bBSD-\d{8}-\d{4}\b", re.IGNORECASE)


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def has_urdu_markers(text: str) -> bool:
    return bool(_words(text) & _URDU_MARKERS)


def has_english_markers(text: str) -> bool:
    return bool(_words(text) & _ENGLISH_MARKERS)


def detect_language(text: str) -> str:
    """``"ur"`` for Roman Urdu, otherwise ``"en"``."""
    return "ur" if has_urdu_markers(text) else "en"


def find_reference(text: str) -> str | None:
    match = _REFERENCE_RE.search(text or "")
    return match.group(0).upper() if match else None


def detect_intent(text: str) -> str:
    lowered = text.lower().strip()
    for intent, keywords in _KEYWORDS:
        for keyword in keywords:
            # Word boundaries stop "hi" firing inside "this"/"Shahid".
            if re.search(rf"\b{re.escape(keyword)}\b", lowered):
                return intent
    return FALLBACK
