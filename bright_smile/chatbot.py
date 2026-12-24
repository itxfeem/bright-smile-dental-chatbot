"""Bilingual (English / Roman Urdu) rule-based booking conversation.

State machine: idle -> treatment -> date -> time -> name -> phone ->
confirm -> done. FAQ questions can interrupt mid-booking; the bot
answers, then repeats the current question instead of losing the draft.
"""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Callable

from . import intents
from .booking import Booking, make_reference
from .catalogue import (TREATMENTS, Treatment, catalogue_text,
                        find_treatment, format_price)
from .config import DEFAULT_CLINIC, ClinicConfig
from .faq import faq_answer
from .inbox import LeadInbox
from .reminders import reminder_text
from .slots import (format_date, format_time, is_open_day, next_open_days,
                    parse_date_input, parse_time_input, slots_for_date)
from .validation import (format_phone_display, normalize_phone,
                         parse_yes_no, validate_name)

IDLE = "idle"
AWAIT_TREATMENT = "await_treatment"
AWAIT_DATE = "await_date"
AWAIT_TIME = "await_time"
AWAIT_NAME = "await_name"
AWAIT_PHONE = "await_phone"
AWAIT_CONFIRM = "await_confirm"


class DentalChatbot:
    def __init__(self, clinic: ClinicConfig = DEFAULT_CLINIC,
                 inbox: LeadInbox | None = None,
                 now_provider: Callable[[], datetime] = datetime.now):
        self.clinic = clinic
        self.inbox = inbox if inbox is not None else LeadInbox()
        self._now_provider = now_provider
        self.language = "en"
        self.stage = IDLE
        self._draft: dict = {}
        self._offered_dates: list[date] = []
        self._offered_slots: list[time] = []

    # -- helpers --------------------------------------------------------
    def _t(self, en: str, ur: str) -> str:
        return ur if self.language == "ur" else en

    def _now(self) -> datetime:
        return self._now_provider()

    def reset(self) -> None:
        self.stage = IDLE
        self._draft = {}
        self._offered_dates = []
        self._offered_slots = []

    def _update_language(self, text: str) -> None:
        # Numbers / names carry no language signal: keep the current one.
        if intents.has_urdu_markers(text):
            self.language = "ur"
        elif intents.has_english_markers(text):
            self.language = "en"

    def _menu(self) -> str:
        return self._t(
            "I can help you book an appointment, share treatment prices, "
            "or answer questions about hours, insurance and emergencies. "
            "Try: 'book a cleaning' or 'root canal price'.",
            "Main appointment book karne, prices batane, aur timings / "
            "insurance / emergency ke sawalon mein madad kar sakta hoon. "
            "Misal: 'mujhe safai ki appointment chahiye' ya "
            "'root canal kitne ka hai'.")

    def _current_prompt(self) -> str:
        prompts = {
            AWAIT_TREATMENT: self._treatment_prompt,
            AWAIT_DATE: self._date_prompt,
            AWAIT_TIME: self._time_prompt,
            AWAIT_NAME: lambda: self._t("May I have your full name?",
                                        "Aap ka pura naam kya hai?"),
            AWAIT_PHONE: lambda: self._t(
                "Your mobile number (e.g. 0300 1234567)?",
                "Aap ka mobile number (misal: 0300 1234567)?"),
            AWAIT_CONFIRM: lambda: self._t(
                "Shall I confirm this booking? (yes/no)",
                "Kya main ye booking confirm kar doon? (haan/nahi)"),
        }
        prompt = prompts.get(self.stage)
        return prompt() if prompt else self._menu()

    # -- prompts ----------------------------------------------------------
    def _treatment_prompt(self) -> str:
        return catalogue_text(self.language) + "\n" + self._t(
            "Which treatment would you like? Reply with a number or name.",
            "Aap ko konsi treatment chahiye? Number ya naam likhein.")

    def _date_prompt(self) -> str:
        booked = {d: self.inbox.booked_slots(d)
                  for d in self._offered_dates}
        # Refresh offers so a slot taken meanwhile cannot be re-offered.
        self._offered_dates = next_open_days(
            self._now().date(), count=3, now=self._now(),
            booked_by_day=booked)
        lines = [self._t("Which day suits you? (Sundays we are closed)",
                         "Konsa din theek rahega? (Itwaar ko clinic band "
                         "hota hai)")]
        for i, day in enumerate(self._offered_dates, start=1):
            lines.append(f"{i}. {format_date(day)}")
        lines.append(self._t(
            "Reply with a number, a date (YYYY-MM-DD), 'tomorrow', "
            "or a weekday name.",
            "Number, tareekh (YYYY-MM-DD), 'kal', ya din ka naam likhein."))
        return "\n".join(lines)

    def _time_prompt(self) -> str:
        day: date = self._draft["date"]
        self._offered_slots = slots_for_date(
            day, self.inbox.booked_slots(day), self._now())
        lines = [self._t(f"Available times on {format_date(day)}:",
                         f"{format_date(day)} ko ye waqt dastiyab hain:")]
        for i, slot in enumerate(self._offered_slots, start=1):
            lines.append(f"{i}. {format_time(slot)}")
        lines.append(self._t("Reply with a number or a time like '3pm'.",
                             "Number ya waqt likhein, misal '3 baje'."))
        return "\n".join(lines)

    # -- main entry -------------------------------------------------------
    def handle(self, text: str) -> str:
        text = (text or "").strip()
        if not text:
            return self._t("Please type a message.", "Meharbani karke "
                           "message likhein.")
        self._update_language(text)
        intent = intents.detect_intent(text)

        # Cancelling an existing booking by reference works from anywhere.
        reference = intents.find_reference(text)
        if reference and intent == intents.CANCEL:
            if self.inbox.cancel(reference):
                self.reset()
                return self._t(
                    f"Booking {reference} has been cancelled. "
                    "Type 'appointment' to book again.",
                    f"Booking {reference} cancel ho gayi hai. "
                    "Dobara booking ke liye 'appointment' likhein.")
            return self._t(
                f"I could not find an active booking {reference}.",
                f"Mujhe active booking {reference} nahi mili.")
        if reference and intent == intents.REMINDER:
            booking = self.inbox.get(reference)
            if booking and booking.status == "confirmed":
                return reminder_text(booking, self.clinic, self.language)
            return self._t(f"No active booking {reference} found.",
                           f"Active booking {reference} nahi mili.")

        if self.stage != IDLE:
            if intent == intents.CANCEL:
                self.reset()
                return self._t("No problem, I have cancelled this booking "
                               "request. " + self._menu(),
                               "Theek hai, maine ye booking request cancel "
                               "kar di hai. " + self._menu())
            if intent in intents.FAQ_INTENTS:
                answer = self._faq_reply(intent, text)
                if answer:
                    return answer + "\n\n" + self._current_prompt()
            return self._handle_booking_step(text)

        return self._handle_idle(text, intent)

    # -- idle -------------------------------------------------------------
    def _faq_reply(self, intent: str, text: str) -> str | None:
        if intent == intents.PRICE:
            treatment = find_treatment(text)
            if treatment:
                return self._t(
                    f"{treatment.name_en}: {format_price(treatment)} "
                    f"(about {treatment.duration_minutes} minutes). "
                    "The dentist confirms the final price after "
                    "examination. Type 'appointment' to book.",
                    f"{treatment.name_ur}: {format_price(treatment)} "
                    f"(taqreeban {treatment.duration_minutes} minute). "
                    "Final price muainay ke baad confirm hota hai. "
                    "Booking ke liye 'appointment' likhein.")
            return catalogue_text(self.language)
        if intent == intents.TREATMENTS:
            return catalogue_text(self.language)
        return faq_answer(intent, self.language, self.clinic)

    def _handle_idle(self, text: str, intent: str) -> str:
        if intent == intents.GREETING:
            return self._t(
                f"Hello! Welcome to {self.clinic.name}, {self.clinic.city}. "
                + self._menu(),
                f"Assalam-o-Alaikum! {self.clinic.name}, "
                f"{self.clinic.city} mein khush amdeed. " + self._menu())
        if intent in intents.FAQ_INTENTS:
            answer = self._faq_reply(intent, text)
            if answer:
                return answer
        if intent == intents.BOOKING:
            treatment = find_treatment(text)
            self._draft = {}
            if treatment:
                self._draft["treatment"] = treatment
                self.stage = AWAIT_DATE
                return (self._t(
                    f"Great, {treatment.name_en} "
                    f"({format_price(treatment)}). ",
                    f"Bohat khoob, {treatment.name_ur} "
                    f"({format_price(treatment)}). ")
                    + self._date_prompt())
            self.stage = AWAIT_TREATMENT
            return self._treatment_prompt()
        if intent == intents.THANKS:
            return self._t("You are welcome! Take care of your smile.",
                           "Khush amdeed! Apni muskurahat ka khayal rakhein.")
        if intent == intents.BYE:
            return self._t("Goodbye, take care!", "Allah Hafiz, apna "
                           "khayal rakhein!")
        if intent == intents.CANCEL:
            return self._t(
                "To cancel, send your booking reference, e.g. "
                "'cancel BSD-20261228-0001'.",
                "Cancel karne ke liye booking reference bhejein, misal "
                "'cancel BSD-20261228-0001'.")
        # A bare treatment mention gets info + a booking nudge.
        treatment = find_treatment(text)
        if treatment:
            return self._t(
                f"{treatment.name_en}: {format_price(treatment)}, about "
                f"{treatment.duration_minutes} minutes. Type 'book "
                f"{treatment.aliases[0] if treatment.aliases else ''}' "
                "to make an appointment.",
                f"{treatment.name_ur}: {format_price(treatment)}, "
                f"taqreeban {treatment.duration_minutes} minute. "
                "Appointment ke liye 'appointment' likhein.")
        return self._t("Sorry, I did not understand. ", "Maaf kijiye, "
                       "samajh nahi aaya. ") + self._menu()

    # -- booking steps ------------------------------------------------------
    def _handle_booking_step(self, text: str) -> str:
        handler = {
            AWAIT_TREATMENT: self._step_treatment,
            AWAIT_DATE: self._step_date,
            AWAIT_TIME: self._step_time,
            AWAIT_NAME: self._step_name,
            AWAIT_PHONE: self._step_phone,
            AWAIT_CONFIRM: self._step_confirm,
        }[self.stage]
        return handler(text)

    def _step_treatment(self, text: str) -> str:
        treatment: Treatment | None = None
        if text.strip().isdigit():
            index = int(text.strip())
            if 1 <= index <= len(TREATMENTS):
                treatment = TREATMENTS[index - 1]
        if treatment is None:
            treatment = find_treatment(text)
        if treatment is None:
            return self._t("I could not match that treatment.\n",
                           "Ye treatment samajh nahi aayi.\n") \
                + self._treatment_prompt()
        self._draft["treatment"] = treatment
        self.stage = AWAIT_DATE
        return self._date_prompt()

    def _step_date(self, text: str) -> str:
        today = self._now().date()
        day: date | None = None
        if text.strip().isdigit():
            index = int(text.strip())
            if 1 <= index <= len(self._offered_dates):
                day = self._offered_dates[index - 1]
        if day is None:
            day = parse_date_input(text, today)
        if day is None:
            return self._t("I could not read that date.\n",
                           "Tareekh samajh nahi aayi.\n") \
                + self._date_prompt()
        if day < today:
            return self._t("That date has passed.\n",
                           "Ye tareekh guzar chuki hai.\n") \
                + self._date_prompt()
        if not is_open_day(day):
            return self._t(
                f"{format_date(day)} is a Sunday and the clinic is "
                "closed.\n",
                f"{format_date(day)} Itwaar hai aur clinic band hota "
                "hai.\n") + self._date_prompt()
        if not slots_for_date(day, self.inbox.booked_slots(day),
                              self._now()):
            return self._t(f"No slots left on {format_date(day)}.\n",
                           f"{format_date(day)} ko koi slot baqi "
                           "nahi.\n") + self._date_prompt()
        self._draft["date"] = day
        self.stage = AWAIT_TIME
        return self._time_prompt()

    def _step_time(self, text: str) -> str:
        slot = parse_time_input(text, self._offered_slots)
        if slot is None:
            return self._t("That time is not available.\n",
                           "Ye waqt dastiyab nahi hai.\n") \
                + self._time_prompt()
        self._draft["time"] = slot
        self.stage = AWAIT_NAME
        return self._current_prompt()

    def _step_name(self, text: str) -> str:
        name = validate_name(text)
        if name is None:
            return self._t(
                "Please share your full name using letters only "
                "(e.g. Ali Raza).",
                "Meharbani karke apna pura naam likhein "
                "(misal: Ali Raza).")
        self._draft["name"] = name
        self.stage = AWAIT_PHONE
        return self._current_prompt()

    def _step_phone(self, text: str) -> str:
        phone = normalize_phone(text)
        if phone is None:
            return self._t(
                "That does not look like a Pakistani mobile number. "
                "Please use the format 0300 1234567.",
                "Ye Pakistani mobile number nahi lagta. "
                "Format ye rakhein: 0300 1234567.")
        self._draft["phone"] = phone
        self.stage = AWAIT_CONFIRM
        treatment: Treatment = self._draft["treatment"]
        summary_en = (
            f"Please confirm:\n"
            f"- Treatment: {treatment.name_en} "
            f"({format_price(treatment)})\n"
            f"- When: {format_date(self._draft['date'])} at "
            f"{format_time(self._draft['time'])}\n"
            f"- Name: {self._draft['name']}\n"
            f"- Mobile: {format_phone_display(phone)}\n"
            "Shall I confirm this booking? (yes/no)")
        summary_ur = (
            f"Meharbani karke confirm karein:\n"
            f"- Treatment: {treatment.name_ur} "
            f"({format_price(treatment)})\n"
            f"- Waqt: {format_date(self._draft['date'])} "
            f"{format_time(self._draft['time'])}\n"
            f"- Naam: {self._draft['name']}\n"
            f"- Mobile: {format_phone_display(phone)}\n"
            "Kya main ye booking confirm kar doon? (haan/nahi)")
        return self._t(summary_en, summary_ur)

    def _step_confirm(self, text: str) -> str:
        answer = parse_yes_no(text)
        if answer is None:
            return self._current_prompt()
        if not answer:
            self.reset()
            return self._t("Okay, I have not booked anything. "
                           + self._menu(),
                           "Theek hai, maine koi booking nahi ki. "
                           + self._menu())
        day: date = self._draft["date"]
        slot: time = self._draft["time"]
        # Re-check the slot: another patient may have taken it meanwhile.
        if slot in self.inbox.booked_slots(day):
            self.stage = AWAIT_TIME
            return self._t(
                "Sorry, that slot was just taken. Please pick another.\n",
                "Maaf kijiye, ye slot abhi book ho gaya hai. "
                "Koi aur waqt chunein.\n") + self._time_prompt()
        treatment: Treatment = self._draft["treatment"]
        booking = Booking(
            reference=make_reference(day, self.inbox.next_sequence()),
            patient_name=self._draft["name"],
            phone=self._draft["phone"],
            treatment_id=treatment.id,
            day=day,
            slot=slot,
            language=self.language,
            created_at=self._now().isoformat(timespec="seconds"),
        )
        self.inbox.add(booking)
        self.reset()
        reminder = reminder_text(booking, self.clinic, self.language)
        return self._t(
            f"Booked! Your reference is {booking.reference}.\n"
            f"{treatment.name_en} on {format_date(day)} at "
            f"{format_time(slot)}.\n\nReminder preview:\n{reminder}",
            f"Booking ho gayi! Aap ka reference {booking.reference} "
            f"hai.\n{treatment.name_ur}, {format_date(day)} "
            f"{format_time(slot)}.\n\nReminder preview:\n{reminder}")
