"""Reminder message generation.

This produces WhatsApp/SMS-ready plain text only. Actually sending it
needs a messaging provider (e.g. WhatsApp Business API) wired in by the
clinic - see the roadmap in the README. No messages are sent here.
"""
from __future__ import annotations

from .booking import Booking
from .catalogue import get_treatment
from .config import DEFAULT_CLINIC, ClinicConfig
from .slots import format_date, format_time


def reminder_text(booking: Booking,
                  clinic: ClinicConfig = DEFAULT_CLINIC,
                  lang: str | None = None) -> str:
    lang = lang or booking.language
    treatment = get_treatment(booking.treatment_id)
    treatment_name = (treatment.name(lang) if treatment
                      else booking.treatment_id)
    when = f"{format_date(booking.day)} at {format_time(booking.slot)}"
    if lang == "ur":
        return (
            f"Assalam-o-Alaikum {booking.patient_name}, ye {clinic.name} "
            f"ki taraf se reminder hai.\n"
            f"Aap ki appointment: {treatment_name}\n"
            f"Waqt: {when}\n"
            f"Booking reference: {booking.reference}\n"
            f"Meharbani karke 10 minute pehle tashreef layein. "
            f"Tabdeeli ya cancel ke liye is number par rabta karein: "
            f"{clinic.phone}"
        )
    return (
        f"Hello {booking.patient_name}, this is a reminder from "
        f"{clinic.name}.\n"
        f"Your appointment: {treatment_name}\n"
        f"When: {when}\n"
        f"Booking reference: {booking.reference}\n"
        f"Please arrive 10 minutes early. To reschedule or cancel, "
        f"contact us at {clinic.phone}."
    )
