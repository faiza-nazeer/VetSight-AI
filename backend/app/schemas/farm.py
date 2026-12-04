
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import datetime
from typing import Optional


class FarmCreate(BaseModel):
    farm_name: str = Field(..., min_length=2, max_length=150)
    owner_name: str = Field(..., min_length=2, max_length=150)

    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=20)

    province: str = "Punjab"
    district: str
    tehsil: Optional[str] = None
    village: Optional[str] = None
    address: Optional[str] = None


class FarmUpdate(BaseModel):
    farm_name: Optional[str] = None
    owner_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None

    province: Optional[str] = None
    district: Optional[str] = None
    tehsil: Optional[str] = None
    village: Optional[str] = None
    address: Optional[str] = None


class FarmResponse(BaseModel):
    id: int
    farm_name: str
    owner_name: str

    email: EmailStr
    phone: str

    province: Optional[str]
    district: str
    tehsil: Optional[str]
    village: Optional[str]
    address: Optional[str]

    created_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)
