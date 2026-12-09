
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class CattleCreate(BaseModel):

    farm_id: str = Field(..., min_length=1)

    tag_number: str = Field(
        ...,
        min_length=1,
        max_length=100
    )

    animal_type: str
    breed: Optional[str] = None
    gender: str

    age_months: Optional[int] = Field(
        default=None,
        ge=0
    )


class CattleUpdate(BaseModel):

    tag_number: Optional[str] = None
    animal_type: Optional[str] = None
    breed: Optional[str] = None
    gender: Optional[str] = None

    age_months: Optional[int] = Field(
        default=None,
        ge=0
    )


class CattleResponse(BaseModel):

    id: str
    farm_id: str
    tag_number: str

    animal_type: str
    breed: Optional[str]
    gender: str
    age_months: Optional[int]

    created_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)
