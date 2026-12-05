"""SQLAlchemy model for bidder/company profiles."""

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from ..database.connection import Base


class Company(Base):
    """Represents a company profile evaluated against tender requirements."""

    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    registration_number = Column(String(120), nullable=True, unique=True)
    industry = Column(String(150), nullable=True)
    annual_turnover = Column(Float, nullable=True)
    years_of_experience = Column(Integer, nullable=True)
    certifications = Column(JSON, nullable=True)
    capabilities = Column(Text, nullable=True)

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
