"""SQLAlchemy models for the Company Digital Twin."""

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.connection import Base


class Company(Base):
    """Represents a bidder's Digital Twin profile used for tender decision intelligence."""

    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    registration_number = Column(String(120), nullable=True, unique=True)
    industry = Column(String(150), nullable=True)

    # Legal & corporate identity
    legal_structure = Column(String(100), nullable=True)
    incorporation_year = Column(Integer, nullable=True)
    tax_id = Column(String(100), nullable=True)
    is_blacklisted = Column(Boolean, nullable=False, default=False)
    headquarters_location = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)

    # Financial capacity
    annual_turnover = Column(Float, nullable=True)
    turnover_currency = Column(String(10), nullable=False, default="INR")
    annual_turnover_history = Column(JSON, nullable=True)
    net_worth = Column(Float, nullable=True)
    liquid_assets = Column(Float, nullable=True)
    credit_limit = Column(Float, nullable=True)
    max_emd_capacity = Column(Float, nullable=True)
    profitability_margin_pct = Column(Float, nullable=True)
    audited_financials_available = Column(Boolean, nullable=False, default=False)

    # Technical capabilities & experience
    years_of_experience = Column(Integer, nullable=True)
    certifications = Column(JSON, nullable=True)
    capabilities = Column(Text, nullable=True)
    technical_domains = Column(JSON, nullable=True)
    tech_stack = Column(JSON, nullable=True)
    service_offerings = Column(JSON, nullable=True)
    max_concurrent_projects = Column(Integer, nullable=True)

    # Geographical capabilities
    operating_regions = Column(JSON, nullable=True)
    delivery_locations = Column(JSON, nullable=True)
    supports_onsite = Column(Boolean, nullable=False, default=True)
    supports_remote = Column(Boolean, nullable=False, default=True)

    # Past tender performance summary counters
    past_tenders_participated = Column(Integer, nullable=False, default=0)
    past_tenders_won = Column(Integer, nullable=False, default=0)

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

    certification_records = relationship(
        "CompanyCertification",
        back_populates="company",
        cascade="all, delete-orphan",
        order_by="CompanyCertification.id",
    )
    projects = relationship(
        "CompanyProject",
        back_populates="company",
        cascade="all, delete-orphan",
        order_by="CompanyProject.id",
    )
    resources = relationship(
        "CompanyResource",
        back_populates="company",
        cascade="all, delete-orphan",
        order_by="CompanyResource.id",
    )
    past_tender_outcomes = relationship(
        "PastTenderOutcome",
        back_populates="company",
        cascade="all, delete-orphan",
        order_by="PastTenderOutcome.id",
    )


class CompanyCertification(Base):
    """Structured certification or compliance credential held by a company."""

    __tablename__ = "company_certifications"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(
        Integer,
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(150), nullable=False, index=True)
    issuing_body = Column(String(200), nullable=True)
    certificate_number = Column(String(120), nullable=True)
    valid_from = Column(Date, nullable=True)
    valid_until = Column(Date, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    company = relationship("Company", back_populates="certification_records")


class CompanyProject(Base):
    """Previous or ongoing project experience for eligibility & track-record matching."""

    __tablename__ = "company_projects"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(
        Integer,
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(255), nullable=False)
    client_name = Column(String(255), nullable=True)
    client_sector = Column(String(100), nullable=True)
    domain = Column(String(150), nullable=True)
    contract_value = Column(Float, nullable=True)
    currency = Column(String(10), nullable=False, default="INR")
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    status = Column(String(50), nullable=False, default="completed")
    location = Column(String(200), nullable=True)
    completion_certificate_available = Column(Boolean, nullable=False, default=False)
    summary = Column(Text, nullable=True)
    technologies_used = Column(JSON, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    company = relationship("Company", back_populates="projects")


class CompanyResource(Base):
    """Available workforce, equipment, facility, or partner resources."""

    __tablename__ = "company_resources"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(
        Integer,
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resource_type = Column(String(50), nullable=False, default="human")
    role_or_name = Column(String(200), nullable=False)
    count = Column(Integer, nullable=False, default=1)
    skill_tags = Column(JSON, nullable=True)
    avg_experience_years = Column(Float, nullable=True)
    availability_pct = Column(Float, nullable=False, default=100.0)
    location = Column(String(200), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    company = relationship("Company", back_populates="resources")


class PastTenderOutcome(Base):
    """Historical tender participation record used for win-rate and learning models."""

    __tablename__ = "past_tender_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(
        Integer,
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tender_title = Column(String(255), nullable=False)
    reference_number = Column(String(120), nullable=True)
    issuing_organization = Column(String(255), nullable=True)
    sector = Column(String(150), nullable=True)
    bid_amount = Column(Float, nullable=True)
    currency = Column(String(10), nullable=False, default="INR")
    outcome = Column(String(50), nullable=False)
    submission_date = Column(Date, nullable=True)
    margin_pct = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    company = relationship("Company", back_populates="past_tender_outcomes")
