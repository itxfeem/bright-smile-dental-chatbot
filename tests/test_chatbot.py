import re
import unittest
from datetime import datetime

from bright_smile.chatbot import AWAIT_CONFIRM, AWAIT_DATE, IDLE, DentalChatbot
from bright_smile.inbox import LeadInbox

# Thursday 24 Dec 2026, 9 AM: today still has every slot free.
NOW = datetime(2026, 12, 24, 9, 0)


def make_bot(inbox=None):
    # NB: an empty LeadInbox is falsy (len == 0), so never use `or` here.
    return DentalChatbot(inbox=inbox if inbox is not None else LeadInbox(),
                         now_provider=lambda: NOW)


def book_cleaning(bot, name="Ali Raza", phone="0300 1234567"):
    bot.handle("book a cleaning")
    bot.handle("1")   # today (Thursday)
    bot.handle("1")   # 10:00 AM
    bot.handle(name)
    bot.handle(phone)
    return bot.handle("yes")


class IdleConversationTests(unittest.TestCase):
    def test_greeting_english_and_urdu(self):
        bot = make_bot()
        self.assertIn("Welcome", bot.handle("hello"))
        self.assertIn("khush amdeed", bot.handle("Assalam-o-Alaikum"))

    def test_price_question_specific_treatment(self):
        reply = make_bot().handle("what is the root canal price?")
        self.assertIn("PKR 12,000-25,000", reply)

    def test_price_question_urdu(self):
        reply = make_bot().handle("safai kitne ki hai?")
        self.assertIn("PKR 3,000-6,000", reply)

    def test_hours_insurance_location_faq(self):
        bot = make_bot()
        self.assertIn("Sunday", bot.handle("what are your hours?"))
        self.assertIn("receipt", bot.handle("do you take insurance?"))
        self.assertIn("Lahore", bot.handle("where are you located?"))

    def test_emergency_gives_triage_not_diagnosis(self):
        reply = make_bot().handle("I have severe pain and swelling")
        self.assertIn("call the clinic", reply)
        self.assertIn("cannot diagnose", reply)

    def test_treatments_list(self):
        self.assertIn("Root Canal",
                      make_bot().handle("what treatments do you offer?"))

    def test_fallback_offers_menu(self):
        self.assertIn("appointment", make_bot().handle("xyzzy"))

    def test_empty_message(self):
        self.assertIn("type a message", make_bot().handle("  "))


class BookingFlowTests(unittest.TestCase):
    def test_full_english_booking(self):
        bot = make_bot()
        reply = book_cleaning(bot)
        self.assertIn("Booked!", reply)
        match = re.search(r"BSD-\d{8}-\d{4}", reply)
        self.assertIsNotNone(match)
        self.assertEqual(len(bot.inbox), 1)
        booking = bot.inbox.bookings[0]
        self.assertEqual(booking.patient_name, "Ali Raza")
        self.assertEqual(booking.phone, "+923001234567")
        self.assertEqual(booking.treatment_id, "cleaning")
        self.assertEqual(bot.stage, IDLE)

    def test_full_urdu_booking(self):
        bot = make_bot()
        bot.handle("mujhe safai ki appointment chahiye")
        bot.handle("kal")          # Friday 25 Dec
        bot.handle("3 baje")       # 3:00 PM
        bot.handle("Fatima Khan")
        bot.handle("+92 321 7654321")
        reply = bot.handle("haan")
        self.assertIn("Booking ho gayi!", reply)
        booking = bot.inbox.bookings[0]
        self.assertEqual(booking.language, "ur")
        self.assertEqual(booking.slot.hour, 15)

    def test_booking_without_treatment_asks_first(self):
        bot = make_bot()
        reply = bot.handle("I want an appointment")
        self.assertIn("Which treatment", reply)
        bot.handle("4")  # root canal by number
        self.assertEqual(bot.stage, AWAIT_DATE)

    def test_sunday_rejected_with_explanation(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        reply = bot.handle("2026-12-27")  # Sunday
        self.assertIn("Sunday", reply)
        self.assertEqual(bot.stage, AWAIT_DATE)

    def test_past_date_rejected(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        self.assertIn("passed", bot.handle("2026-12-20"))

    def test_invalid_phone_retries_then_accepts(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        bot.handle("1")
        bot.handle("1")
        bot.handle("Ali Raza")
        self.assertIn("Pakistani mobile", bot.handle("12345"))
        reply = bot.handle("0300 1234567")
        self.assertIn("Please confirm", reply)
        self.assertEqual(bot.stage, AWAIT_CONFIRM)

    def test_invalid_name_retries(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        bot.handle("1")
        bot.handle("1")
        self.assertIn("full name", bot.handle("Ali123"))
        self.assertIn("mobile number", bot.handle("Ali Raza"))

    def test_decline_at_confirmation_books_nothing(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        bot.handle("1")
        bot.handle("1")
        bot.handle("Ali Raza")
        bot.handle("0300 1234567")
        reply = bot.handle("no")
        self.assertIn("not booked", reply)
        self.assertEqual(len(bot.inbox), 0)
        self.assertEqual(bot.stage, IDLE)

    def test_cancel_mid_flow(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        reply = bot.handle("cancel")
        self.assertIn("cancelled this booking request", reply)
        self.assertEqual(bot.stage, IDLE)

    def test_faq_interrupt_keeps_draft(self):
        bot = make_bot()
        bot.handle("book a cleaning")
        reply = bot.handle("what are your hours?")
        self.assertIn("Monday to Saturday", reply)
        self.assertIn("Which day", reply)  # re-prompts current step
        self.assertEqual(bot.stage, AWAIT_DATE)

    def test_double_booking_same_slot_prevented(self):
        inbox = LeadInbox()
        first, second = make_bot(inbox), make_bot(inbox)
        book_cleaning(first)
        # Second patient is offered slots without the taken 10 AM.
        second.handle("book a cleaning")
        reply = second.handle("1")
        self.assertNotIn("10:00 AM", reply)
        self.assertIn("11:00 AM", reply)

    def test_references_are_unique_and_sequential(self):
        bot = make_bot()
        book_cleaning(bot)
        # Second booking, different slot.
        bot.handle("book a filling")
        bot.handle("1")
        bot.handle("1")  # now 11 AM (10 AM taken)
        bot.handle("Sara Ahmed")
        bot.handle("0321 7654321")
        bot.handle("yes")
        refs = [b.reference for b in bot.inbox.bookings]
        self.assertEqual(len(set(refs)), 2)
        self.assertTrue(refs[0].endswith("-0001"))
        self.assertTrue(refs[1].endswith("-0002"))


class CancelAndReminderTests(unittest.TestCase):
    def test_cancel_by_reference_frees_slot(self):
        bot = make_bot()
        book_cleaning(bot)
        reference = bot.inbox.bookings[0].reference
        reply = bot.handle(f"cancel {reference}")
        self.assertIn("cancelled", reply)
        self.assertEqual(bot.inbox.bookings[0].status, "cancelled")
        # Slot is bookable again.
        bot.handle("book a cleaning")
        self.assertIn("10:00 AM", bot.handle("1"))

    def test_cancel_unknown_reference(self):
        reply = make_bot().handle("cancel BSD-20261228-9999")
        self.assertIn("could not find", reply)

    def test_reminder_by_reference(self):
        bot = make_bot()
        book_cleaning(bot)
        reference = bot.inbox.bookings[0].reference
        reply = bot.handle(f"reminder {reference}")
        self.assertIn("Ali Raza", reply)
        self.assertIn(reference, reply)


if __name__ == "__main__":
    unittest.main()
