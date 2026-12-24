"""FAQ answers (prices are handled from the catalogue in the chatbot)."""
from __future__ import annotations

from . import intents
from .config import DEFAULT_CLINIC, ClinicConfig


def faq_answer(intent: str, lang: str = "en",
               clinic: ClinicConfig = DEFAULT_CLINIC) -> str | None:
    """Return an FAQ answer, or ``None`` if *intent* is not an FAQ."""
    ur = lang == "ur"
    if intent == intents.HOURS:
        if ur:
            return (f"Hum Peer se Hafta (Monday-Saturday) "
                    f"{clinic.opens} se {clinic.closes} tak khule hain "
                    f"(lunch break {clinic.lunch_break}). "
                    f"{clinic.closed_day_ur} ko clinic band hota hai.")
        return (f"We are open Monday to Saturday, {clinic.opens} to "
                f"{clinic.closes} (lunch break {clinic.lunch_break}). "
                f"The clinic is closed on {clinic.closed_day_en}.")
    if intent == intents.INSURANCE:
        if ur:
            return ("Hum cash aur card dono lete hain. Insurance claim ke "
                    "liye hum aap ko stamped receipt aur treatment summary "
                    "de dete hain jo aap apni insurance company ko jama "
                    "kara sakte hain. Panel coverage confirm karne ke liye "
                    f"front desk se rabta karein: {clinic.phone}")
        return ("We accept cash and card. For insurance claims we provide "
                "a stamped receipt and treatment summary you can submit to "
                "your insurer. To confirm panel coverage, please contact "
                f"the front desk: {clinic.phone}")
    if intent == intents.EMERGENCY:
        # Triage guidance only - never a diagnosis.
        if ur:
            return ("Ye sun kar afsos hua. Tez dard, soojan, khoon ya "
                    "toota hua daant emergency ho sakta hai - meharbani "
                    f"karke foran clinic ko call karein: {clinic.phone}. "
                    "Agar soojan barh rahi hai, bukhar hai ya saans lene "
                    "mein mushkil hai to qareebi hospital ki emergency "
                    "mein jayein. Main diagnosis nahi de sakta, lekin "
                    "main aap ke liye jald tareen appointment book kar "
                    "sakta hoon - 'appointment' likhein.")
        return ("Sorry to hear that. Severe pain, swelling, bleeding or a "
                "broken tooth can be an emergency - please call the clinic "
                f"right away: {clinic.phone}. If swelling is spreading, "
                "you have a fever, or breathing is difficult, go to the "
                "nearest hospital emergency department. I cannot diagnose, "
                "but I can book you the earliest appointment - "
                "type 'appointment'.")
    if intent == intents.LOCATION:
        if ur:
            return (f"Hum {clinic.address} par hain. "
                    f"Rabta number: {clinic.phone}")
        return (f"You can find us at {clinic.address}. "
                f"Contact: {clinic.phone}")
    return None
