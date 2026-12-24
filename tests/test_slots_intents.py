import unittest
from datetime import date, datetime, time

from bright_smile import intents
from bright_smile.intents import detect_intent, detect_language
from bright_smile.slots import (SLOT_TIMES, format_time, is_open_day,
                                next_open_days, parse_date_input,
                                parse_time_input, slots_for_date)

THURSDAY = date(2026, 12, 24)
SUNDAY = date(2026, 12, 27)
MONDAY = date(2026, 12, 28)


class SlotTests(unittest.TestCase):
    def test_sunday_closed(self):
        self.assertFalse(is_open_day(SUNDAY))
        self.assertTrue(is_open_day(MONDAY))
        self.assertEqual(slots_for_date(SUNDAY), [])

    def test_no_lunch_slot(self):
        self.assertNotIn(time(13, 0), SLOT_TIMES)
        self.assertEqual(len(slots_for_date(MONDAY)), len(SLOT_TIMES))

    def test_booked_slots_excluded(self):
        free = slots_for_date(MONDAY, booked={time(10, 0), time(15, 0)})
        self.assertNotIn(time(10, 0), free)
        self.assertNotIn(time(15, 0), free)

    def test_past_slots_today_excluded(self):
        now = datetime(2026, 12, 24, 16, 30)
        free = slots_for_date(THURSDAY, now=now)
        self.assertEqual(free, [time(17, 0), time(18, 0), time(19, 0)])

    def test_past_day_has_no_slots(self):
        now = datetime(2026, 12, 24, 9, 0)
        self.assertEqual(slots_for_date(date(2026, 12, 23), now=now), [])

    def test_next_open_days_skips_sunday(self):
        days = next_open_days(date(2026, 12, 26), count=3)  # Saturday
        self.assertEqual(days, [date(2026, 12, 26), MONDAY,
                                date(2026, 12, 29)])
        self.assertNotIn(SUNDAY, days)

    def test_next_open_days_skips_full_day(self):
        full = {THURSDAY: set(SLOT_TIMES)}
        days = next_open_days(THURSDAY, count=1, booked_by_day=full)
        self.assertEqual(days, [date(2026, 12, 25)])

    def test_format_time(self):
        self.assertEqual(format_time(time(10, 0)), "10:00 AM")
        self.assertEqual(format_time(time(15, 0)), "3:00 PM")


class ParseDateTests(unittest.TestCase):
    def test_relative_words(self):
        self.assertEqual(parse_date_input("today", THURSDAY), THURSDAY)
        self.assertEqual(parse_date_input("aaj", THURSDAY), THURSDAY)
        self.assertEqual(parse_date_input("tomorrow", THURSDAY),
                         date(2026, 12, 25))
        self.assertEqual(parse_date_input("kal", THURSDAY),
                         date(2026, 12, 25))
        self.assertEqual(parse_date_input("parso", THURSDAY),
                         date(2026, 12, 26))

    def test_explicit_formats(self):
        self.assertEqual(parse_date_input("2026-12-28", THURSDAY), MONDAY)
        self.assertEqual(parse_date_input("28/12/2026", THURSDAY), MONDAY)

    def test_weekday_names_en_and_ur(self):
        self.assertEqual(parse_date_input("monday", THURSDAY), MONDAY)
        self.assertEqual(parse_date_input("pir", THURSDAY), MONDAY)
        self.assertEqual(parse_date_input("itwaar", THURSDAY), SUNDAY)

    def test_garbage(self):
        self.assertIsNone(parse_date_input("next week maybe", THURSDAY))
        self.assertIsNone(parse_date_input("", THURSDAY))


class ParseTimeTests(unittest.TestCase):
    def setUp(self):
        self.available = slots_for_date(MONDAY)

    def test_index(self):
        self.assertEqual(parse_time_input("1", self.available), time(10, 0))
        self.assertIsNone(parse_time_input("99", self.available))

    def test_clock_formats(self):
        self.assertEqual(parse_time_input("3pm", self.available), time(15, 0))
        self.assertEqual(parse_time_input("3:00 pm", self.available),
                         time(15, 0))
        self.assertEqual(parse_time_input("15:00", self.available),
                         time(15, 0))
        self.assertEqual(parse_time_input("10am", self.available),
                         time(10, 0))

    def test_baje(self):
        self.assertEqual(parse_time_input("3 baje", self.available),
                         time(15, 0))
        self.assertEqual(parse_time_input("11 baje", self.available),
                         time(11, 0))

    def test_unavailable_or_garbage(self):
        self.assertIsNone(parse_time_input("1pm", self.available))  # lunch
        self.assertIsNone(parse_time_input("whenever", self.available))


class IntentTests(unittest.TestCase):
    def test_language_detection(self):
        self.assertEqual(detect_language("mujhe appointment chahiye"), "ur")
        self.assertEqual(detect_language("I want an appointment"), "en")

    def test_price_beats_booking_when_asking_cost(self):
        self.assertEqual(detect_intent("safai kitne ki hai?"),
                         intents.PRICE)
        self.assertEqual(detect_intent("what is the root canal price?"),
                         intents.PRICE)

    def test_booking_intent(self):
        self.assertEqual(detect_intent("book a cleaning"), intents.BOOKING)
        self.assertEqual(
            detect_intent("mujhe safai ki appointment chahiye"),
            intents.BOOKING)

    def test_faq_intents(self):
        self.assertEqual(detect_intent("what are your timings?"),
                         intents.HOURS)
        self.assertEqual(detect_intent("do you accept insurance?"),
                         intents.INSURANCE)
        self.assertEqual(detect_intent("clinic kahan hai?"),
                         intents.LOCATION)

    def test_emergency_first(self):
        self.assertEqual(detect_intent("tez dard hai, emergency hai"),
                         intents.EMERGENCY)
        self.assertEqual(detect_intent("my face has swelling"),
                         intents.EMERGENCY)

    def test_greeting_thanks_bye_cancel(self):
        self.assertEqual(detect_intent("hello"), intents.GREETING)
        self.assertEqual(detect_intent("shukriya"), intents.THANKS)
        self.assertEqual(detect_intent("allah hafiz"), intents.BYE)
        self.assertEqual(detect_intent("cancel BSD-20261228-0001"),
                         intents.CANCEL)

    def test_no_substring_false_positives(self):
        # "hi" inside "this" must not read as a greeting.
        self.assertEqual(detect_intent("this thing"), intents.FALLBACK)


if __name__ == "__main__":
    unittest.main()
