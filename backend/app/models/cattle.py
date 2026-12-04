
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Float
)
from sqlalchemy.sql import func

from app.db.database import Base


class Cattle(Base):
    __tablename__ = "cattle"

    id = Column(Integer, primary_key=True, index=True)

    farm_id = Column(
        Integer,
        ForeignKey("farms.id"),
        nullable=False,
        index=True
    )

    tag_number = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    animal_type = Column(
        String(20),
        nullable=False,
        default="Cattle"
    )

    breed = Column(
        String(100),
        nullable=True
    )

    gender = Column(
        String(20),
        nullable=False
    )

    age_months = Column(
        Integer,
        nullable=True
    )

    weight_kg = Column(
        Float,
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
