"""Sample clinic configuration.

All values here are illustrative sample data for a showcase project.
Swap them for a real clinic's details before any production use.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClinicConfig:
    name: str = "Bright Smile Dental"
    city: str = "Lahore"
    # Obviously-sample contact details; not a real clinic.
    address: str = "Main Boulevard, Lahore (sample address)"
    phone: str = "+92 300 1234567"
    opens: str = "10:00 AM"
    closes: str = "8:00 PM"
    lunch_break: str = "1:00 PM - 2:00 PM"
    closed_day_en: str = "Sunday"
    closed_day_ur: str = "Itwaar (Sunday)"


DEFAULT_CLINIC = ClinicConfig()
