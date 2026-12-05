
"""Request bodies for the authentication endpoints."""

import re
from typing import Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.utils.districts import is_valid_region

PHONE_RE = re.compile(r"^[0-9+\-\s]{10,15}$")


class RegisterIn(BaseModel):
    # Public registration is only for farmers and vets.
    # Admins are created with a script.
    role: Literal["farmer", "vet"]

    firstName: str = Field(min_length=1, max_length=50)
    lastName: str = Field(min_length=1, max_length=50)
    email: EmailStr
    phone: str | None = ""
    region: str

    # Required for vets; optional for farmers.
    qualification: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    password: str = Field(min_length=8, max_length=128)

    @field_validator("firstName", "lastName")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str:
        v = (v or "").strip()
        if v and not PHONE_RE.match(v):
            raise ValueError("invalid phone number")
        return v

    @field_validator("region")
    @classmethod
    def check_region(cls, v: str) -> str:
        if not is_valid_region(v):
            raise ValueError("unknown district")
        return v

    @field_validator("qualification")
    @classmethod
    def clean_qualification(cls, v: str | None) -> str | None:
        if v is None:
            return None

        v = v.strip()
        return v or None

    @model_validator(mode="after")
    def require_vet_qualification(self):
        if self.role == "vet" and not self.qualification:
            raise ValueError(
                "Qualification is required for veterinarians"
            )
        return self


class VerifyOtpIn(BaseModel):
    email: EmailStr
    otp: str = Field(max_length=12)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("otp")
    @classmethod
    def strip_otp(cls, v: str) -> str:
        return v.strip()


class ResendOtpIn(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()


class LoginIn(BaseModel):
    # A wrongly typed email should give invalid_credentials,
    # not a format validation error.
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.strip().lower()
