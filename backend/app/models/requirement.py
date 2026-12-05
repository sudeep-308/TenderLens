"""SQLAlchemy model for extracted tender requirements."""

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.connection import Base


class Requirement(Base):
    """Represents a financial, technical, or eligibility requirement from a tender."""

    __tablename__ = "requirements"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(
        Integer,
        ForeignKey("tenders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category = Column(String(50), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    mandatory = Column(Boolean, nullable=False, default=True)
    keywords_matched = Column(JSON, nullable=True)
    confidence_score = Column(Float, nullable=False, default=0.0)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    tender = relationship("Tender", back_populates="requirements")
