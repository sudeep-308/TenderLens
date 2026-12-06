"""SQLAlchemy model for persisted end-to-end tender decision analyses."""

from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.sql import func

from ..database.connection import Base


class TenderAnalysisRecord(Base):
    """Stores a consolidated eligibility, risk, competitiveness, and Bid/No-Bid snapshot."""

    __tablename__ = "tender_analysis_records"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(
        Integer,
        ForeignKey("tenders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_id = Column(
        Integer,
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    eligibility_status = Column(String(20), nullable=False)
    eligibility_score = Column(Float, nullable=False)
    overall_risk_score = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)
    competitiveness_score = Column(Float, nullable=False)
    recommendation = Column(String(30), nullable=False, index=True)
    confidence_score = Column(Float, nullable=False)
    estimated_bid_value = Column(Float, nullable=True)
    recommended_margin_pct = Column(Float, nullable=True)

    analysis_payload = Column(JSON, nullable=False)
    report_path = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
