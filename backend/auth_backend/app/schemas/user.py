
"""Request bodies for profile and admin endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.auth import PHONE_RE
from app.utils.districts import is_valid_region


class UpdateProfileIn(BaseModel):
    """PATCH /users/me. Only submitted fields are changed."""

    name: str | None = Field(default=None, max_length=100)
    phone: str | None = None
    region: str | None = None

    # Vet-only profile fields.
    qualification: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )
    specialty: str | None = Field(default=None, max_length=100)
    clinicAddress: str | None = Field(default=None, max_length=300)

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str | None) -> str | None:
        if v is None:
            return None

        v = v.strip()

        if not v:
            raise ValueError("must not be empty")

        return v

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        if v is None:
            return None

        v = v.strip()

        if v and not PHONE_RE.match(v):
            raise ValueError("invalid phone number")

        return v

    @field_validator("region")
    @classmethod
    def check_region(cls, v: str | None) -> str | None:
        if v is not None and not is_valid_region(v):
            raise ValueError("unknown district")

        return v

    @field_validator("qualification")
    @classmethod
    def clean_qualification(cls, v: str | None) -> str | None:
        if v is None:
            return None

        v = v.strip()

        if not v:
            raise ValueError("qualification must not be empty")

        return v


class AvailabilityIn(BaseModel):
    availableSlots: list[datetime] = Field(max_length=500)


class UserStatusIn(BaseModel):
    status: Literal["active", "pending", "blocked", "rejected"]
