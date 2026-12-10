"""Request bodies for appointments and prescriptions."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AppointmentIn(BaseModel):
    """POST /appointments (farmer books a vet)."""

    doctorId: str = Field(min_length=1)
    farmId: str = Field(min_length=1)
    healthRecordId: str | None = None
    appointmentType: Literal["farm-visit", "in-person"]
    scheduledAt: datetime


class AppointmentUpdateIn(BaseModel):
    """PATCH /appointments/{id}."""

    action: Literal[
        "confirm", "reschedule", "complete", "cancel", "accept-reschedule"
    ]
    scheduledAt: datetime | None = None
    notes: str | None = Field(default=None, max_length=2000)
    reason: str | None = Field(default=None, max_length=300)


class MedicineIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    dosage: str = Field(min_length=1, max_length=120)
    duration: str = Field(min_length=1, max_length=120)

    @field_validator("name", "dosage", "duration")
    @classmethod
    def strip_text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v


class PrescriptionIn(BaseModel):
    """POST /appointments/{id}/prescription."""

    medicine: list[MedicineIn] = Field(min_length=1, max_length=20)
    notes: str = Field(default="", max_length=2000)
