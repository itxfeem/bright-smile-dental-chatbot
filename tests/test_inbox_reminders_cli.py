import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

from bright_smile.booking import Booking, make_reference
from bright_smile.cli import run_demo, run_interactive
from bright_smile.inbox import LeadInbox
from bright_smile.reminders import reminder_text

ROOT = Path(__file__).resolve().parents[1]


def sample_booking(reference="BSD-20261228-0001", **overrides):
    data = dict(reference=reference, patient_name="Ali Raza",
                phone="+923001234567", treatment_id="cleaning",
                day=date(2026, 12, 28), slot=time(15, 0), language="en",
                created_at="2026-12-24T09:00:00")
    data.update(overrides)
    return Booking(**data)


class BookingTests(unittest.TestCase):
    def test_reference_format(self):
        self.assertEqual(make_reference(date(2026, 12, 28), 1),
                         "BSD-20261228-0001")
        self.assertEqual(make_reference(date(2026, 12, 28), 42),
                         "BSD-20261228-0042")

    def test_reference_rejects_bad_sequence(self):
        with self.assertRaises(ValueError):
            make_reference(date(2026, 12, 28), 0)

    def test_dict_round_trip(self):
        booking = sample_booking()
        self.assertEqual(Booking.from_dict(booking.to_dict()), booking)


class InboxTests(unittest.TestCase):
    def test_add_get_cancel(self):
        inbox = LeadInbox()
        inbox.add(sample_booking())
        self.assertIsNotNone(inbox.get("bsd-20261228-0001"))  # case-free
        self.assertTrue(inbox.cancel("BSD-20261228-0001"))
        self.assertFalse(inbox.cancel("BSD-20261228-0001"))  # already done
        self.assertFalse(inbox.cancel("BSD-20261228-9999"))

    def test_duplicate_reference_rejected(self):
        inbox = LeadInbox([sample_booking()])
        with self.assertRaises(ValueError):
            inbox.add(sample_booking())

    def test_booked_slots_only_confirmed(self):
        inbox = LeadInbox([sample_booking(),
                           sample_booking("BSD-20261228-0002",
                                          slot=time(16, 0),
                                          status="cancelled")])
        self.assertEqual(inbox.booked_slots(date(2026, 12, 28)),
                         {time(15, 0)})

    def test_next_sequence_never_reuses(self):
        inbox = LeadInbox([sample_booking(status="cancelled")])
        self.assertEqual(inbox.next_sequence(), 2)

    def test_json_export_and_reload(self):
        inbox = LeadInbox([sample_booking()])
        data = json.loads(inbox.to_json())
        self.assertEqual(data[0]["patient_name"], "Ali Raza")
        self.assertEqual(len(LeadInbox.from_json(inbox.to_json())), 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = inbox.export_json(Path(tmp) / "leads.json")
            self.assertTrue(path.exists())

    def test_csv_export_escapes_and_headers(self):
        inbox = LeadInbox([sample_booking(patient_name="Raza, Ali")])
        csv_text = inbox.to_csv()
        self.assertIn("reference,patient_name,phone", csv_text)
        self.assertIn('"Raza, Ali"', csv_text)
        self.assertIn("Teeth Cleaning", csv_text)
        with tempfile.TemporaryDirectory() as tmp:
            path = inbox.export_csv(Path(tmp) / "leads.csv")
            self.assertIn("BSD-20261228-0001",
                          path.read_text(encoding="utf-8"))


class ReminderTests(unittest.TestCase):
    def test_english_reminder(self):
        text = reminder_text(sample_booking())
        self.assertIn("Ali Raza", text)
        self.assertIn("BSD-20261228-0001", text)
        self.assertIn("3:00 PM", text)

    def test_urdu_reminder(self):
        text = reminder_text(sample_booking(language="ur"))
        self.assertIn("Assalam-o-Alaikum", text)
        self.assertIn("reminder hai", text)


class CliTests(unittest.TestCase):
    def test_demo_books_appointment(self):
        out = io.StringIO()
        bot = run_demo(out=out)
        transcript = out.getvalue()
        self.assertIn("Booking ho gayi!", transcript)
        self.assertEqual(len(bot.inbox), 1)

    def test_interactive_quit_and_eof(self):
        out = io.StringIO()
        run_interactive(inp=io.StringIO("hello\nquit\n"), out=out)
        self.assertIn("Allah Hafiz", out.getvalue())
        out = io.StringIO()
        run_interactive(inp=io.StringIO(""), out=out)  # EOF must not hang
        self.assertIn("Welcome", out.getvalue())

    def test_module_demo_subprocess(self):
        result = subprocess.run(
            [sys.executable, "-m", "bright_smile", "--demo"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("BSD-", result.stdout)

    def test_demo_with_exports_subprocess(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "leads.json"
            csv_path = Path(tmp) / "leads.csv"
            result = subprocess.run(
                [sys.executable, "main.py", "--demo",
                 "--export-json", str(json_path),
                 "--export-csv", str(csv_path)],
                cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(
                json_path.read_text(encoding="utf-8"))), 1)
            self.assertIn("Ali Raza",
                          csv_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
