"""Front-desk lead inbox: store bookings, export JSON/CSV for follow-up."""
from __future__ import annotations

import csv
import io
import json
from datetime import date, time
from pathlib import Path

from .booking import Booking
from .catalogue import get_treatment

CSV_FIELDS = ["reference", "patient_name", "phone", "treatment",
              "date", "time", "status", "language", "created_at"]


class LeadInbox:
    """In-memory booking store with export for the front desk.

    A production deployment would back this with a database; the export
    formats are the contract a clinic can open in Excel/Sheets today.
    """

    def __init__(self, bookings: list[Booking] | None = None):
        self._bookings: list[Booking] = list(bookings or [])

    def __len__(self) -> int:
        return len(self._bookings)

    @property
    def bookings(self) -> list[Booking]:
        return list(self._bookings)

    def add(self, booking: Booking) -> Booking:
        if self.get(booking.reference) is not None:
            raise ValueError(f"duplicate reference {booking.reference}")
        self._bookings.append(booking)
        return booking

    def get(self, reference: str) -> Booking | None:
        wanted = (reference or "").strip().upper()
        for booking in self._bookings:
            if booking.reference.upper() == wanted:
                return booking
        return None

    def cancel(self, reference: str) -> bool:
        booking = self.get(reference)
        if booking is None or booking.status == "cancelled":
            return False
        booking.status = "cancelled"
        return True

    def booked_slots(self, day: date) -> set[time]:
        return {b.slot for b in self._bookings
                if b.day == day and b.status == "confirmed"}

    def next_sequence(self) -> int:
        """Next reference sequence, never reusing a cancelled booking's."""
        highest = 0
        for booking in self._bookings:
            tail = booking.reference.rsplit("-", 1)[-1]
            if tail.isdigit():
                highest = max(highest, int(tail))
        return highest + 1

    # -- export ---------------------------------------------------------
    def to_json(self) -> str:
        return json.dumps([b.to_dict() for b in self._bookings],
                          indent=2, ensure_ascii=False)

    def export_json(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_json() + "\n", encoding="utf-8")
        return target

    def _csv_row(self, booking: Booking) -> dict:
        treatment = get_treatment(booking.treatment_id)
        return {
            "reference": booking.reference,
            "patient_name": booking.patient_name,
            "phone": booking.phone,
            "treatment": treatment.name_en if treatment
                         else booking.treatment_id,
            "date": booking.day.isoformat(),
            "time": booking.slot.strftime("%H:%M"),
            "status": booking.status,
            "language": booking.language,
            "created_at": booking.created_at,
        }

    def to_csv(self) -> str:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for booking in self._bookings:
            writer.writerow(self._csv_row(booking))
        return buffer.getvalue()

    def export_csv(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_csv(), encoding="utf-8", newline="")
        return target

    @classmethod
    def from_json(cls, text: str) -> "LeadInbox":
        return cls([Booking.from_dict(item) for item in json.loads(text)])
