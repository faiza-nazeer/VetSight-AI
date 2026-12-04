
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey
)
from sqlalchemy.sql import func

from app.db.database import Base


class DiseasePrediction(Base):

    __tablename__ = "disease_predictions"

    id = Column(Integer, primary_key=True, index=True)

    farm_id = Column(
        Integer,
        ForeignKey("farms.id"),
        nullable=True,
        index=True
    )

    image_id = Column(
        Integer,
        ForeignKey("cattle_images.id"),
        nullable=True,
        unique=True,
        index=True
    )

    predicted_disease = Column(
        String(100),
        nullable=False
    )

    confidence = Column(
        Float,
        nullable=False
    )

    age_years = Column(Float, nullable=True)

    gender = Column(String(30), nullable=True)

    weight_kg = Column(Float, nullable=True)

    prediction_status = Column(
        String(50),
        default="completed",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
