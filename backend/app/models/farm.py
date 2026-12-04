from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.db.database import Base


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)

    farm_name = Column(String(150), nullable=False)
    owner_name = Column(String(150), nullable=False)

    email = Column(String(255), nullable=False, index=True)
    phone = Column(String(20), nullable=False)

    province = Column(String(100), default="Punjab")
    district = Column(String(100), nullable=False)
    tehsil = Column(String(100), nullable=True)
    village = Column(String(150), nullable=True)

    address = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
