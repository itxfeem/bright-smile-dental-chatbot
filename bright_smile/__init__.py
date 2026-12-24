"""Bright Smile Dental - bilingual clinic booking chatbot engine.

Showcase/portfolio project: intent+rule based, offline, standard
library only, no API keys. Sample clinic data throughout.
"""
from .booking import Booking, make_reference
from .catalogue import TREATMENTS, Treatment, find_treatment, format_price
from .chatbot import DentalChatbot
from .config import DEFAULT_CLINIC, ClinicConfig
from .inbox import LeadInbox
from .reminders import reminder_text
from .validation import normalize_phone, validate_name

__version__ = "1.0.0"
__all__ = [
    "Booking", "make_reference", "TREATMENTS", "Treatment",
    "find_treatment", "format_price", "DentalChatbot",
    "DEFAULT_CLINIC", "ClinicConfig", "LeadInbox", "reminder_text",
    "normalize_phone", "validate_name", "__version__",
]
