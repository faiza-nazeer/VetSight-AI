from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.database import Base


class CattleImage(Base):
    __tablename__ = "cattle_images"

    id = Column(Integer, primary_key=True, index=True)

    cattle_id = Column(
        Integer,
        ForeignKey("cattle.id"),
        nullable=False
    )

    image_path = Column(String(500), nullable=False)

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
