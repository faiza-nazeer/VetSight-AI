
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class DiseasePredictionCreate(BaseModel):

    image_id: int = Field(..., gt=0)

    predicted_disease: str = Field(
        ...,
        min_length=2,
        max_length=100
    )

    confidence: float = Field(
        ...,
        ge=0,
        le=100
    )

    age_years: Optional[float] = Field(
        default=None,
        ge=0,
        le=30
    )

    gender: Optional[str] = None

    weight_kg: Optional[float] = Field(
        default=None,
        gt=0
    )

    prediction_status: str = "completed"


class DiseasePredictionResponse(BaseModel):

    id: int = Field(serialization_alias="_id")

    farm_id: int = Field(serialization_alias="farmId")

    image_id: int = Field(serialization_alias="imageId")

    predicted_disease: str = Field(
        serialization_alias="disease"
    )

    confidence: float

    age_years: Optional[float] = Field(
        default=None,
        serialization_alias="ageYears"
    )

    gender: Optional[str] = None

    weight_kg: Optional[float] = Field(
        default=None,
        serialization_alias="weightKg"
    )

    prediction_status: str

    created_at: Optional[datetime] = Field(
        default=None,
        serialization_alias="createdAt"
    )

    model_config = ConfigDict(
        from_attributes=True,
        serialize_by_alias=True
    )
