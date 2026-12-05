"""SQLAlchemy model for uploaded tender documents."""

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.connection import Base


class Tender(Base):
    """Represents a tender / RFP document ingested into TenderLens."""

    __tablename__ = "tenders"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    reference_number = Column(String(120), nullable=True, index=True)
    issuing_organization = Column(String(255), nullable=True)

    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    total_pages = Column(Integer, nullable=False, default=0)

    extracted_text = Column(Text, nullable=True)
    pages_data = Column(JSON, nullable=True)
    status = Column(String(50), nullable=False, default="uploaded", index=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    requirements = relationship(
        "Requirement",
        back_populates="tender",
        cascade="all, delete-orphan",
        order_by="Requirement.id",
    )
