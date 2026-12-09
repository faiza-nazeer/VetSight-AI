from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime


class DiseasePredictionCreate(BaseModel):

    image_id: str = Field(..., min_length=1)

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

    id: str = Field(serialization_alias="_id")

    farm_id: str = Field(serialization_alias="farmId")

    image_id: str = Field(serialization_alias="imageId")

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

    cattle_id: Optional[str] = Field(
        default=None,
        serialization_alias="cattleId"
    )

    tag_number: Optional[str] = Field(
        default=None,
        serialization_alias="tagNumber"
    )

    image_path: Optional[str] = Field(
        default=None,
        serialization_alias="imagePath"
    )

    image_url: Optional[str] = Field(
        default=None,
        serialization_alias="imageUrl"
    )

    created_at: Optional[datetime] = Field(
        default=None,
        serialization_alias="createdAt"
    )

    model_config = ConfigDict(
        from_attributes=True,
        serialize_by_alias=True
    )