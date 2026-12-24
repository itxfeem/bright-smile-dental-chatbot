"""Booking record and reference generation."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time


def make_reference(day: date, sequence: int) -> str:
    """``BSD-20261228-0001`` - readable over the phone, sortable by date."""
    if sequence < 1:
        raise ValueError("sequence must be >= 1")
    return f"BSD-{day:%Y%m%d}-{sequence:04d}"


@dataclass
class Booking:
    reference: str
    patient_name: str
    phone: str  # normalized +923XXXXXXXXX
    treatment_id: str
    day: date
    slot: time
    language: str = "en"
    status: str = "confirmed"  # confirmed | cancelled
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        return {
            "reference": self.reference,
            "patient_name": self.patient_name,
            "phone": self.phone,
            "treatment_id": self.treatment_id,
            "date": self.day.isoformat(),
            "time": self.slot.strftime("%H:%M"),
            "language": self.language,
            "status": self.status,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Booking":
        return cls(
            reference=data["reference"],
            patient_name=data["patient_name"],
            phone=data["phone"],
            treatment_id=data["treatment_id"],
            day=date.fromisoformat(data["date"]),
            slot=time.fromisoformat(data["time"]),
            language=data.get("language", "en"),
            status=data.get("status", "confirmed"),
            created_at=data.get("created_at", ""),
        )
