"""Pydantic schemas for the Company Digital Twin."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ProjectStatus = Literal["completed", "ongoing"]
ResourceType = Literal["human", "equipment", "facility", "partner"]
TenderOutcomeType = Literal["won", "lost", "disqualified", "withdrawn"]


class CertificationBase(BaseModel):
    """Shared fields for a company certification."""

    name: str = Field(..., min_length=1, max_length=150)
    issuing_body: str | None = Field(None, max_length=200)
    certificate_number: str | None = Field(None, max_length=120)
    valid_from: date | None = None
    valid_until: date | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> "CertificationBase":
        """Ensure certificate expiry is not earlier than issue date."""
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("valid_until cannot be earlier than valid_from.")
        return self


class CertificationCreate(CertificationBase):
    """Schema for adding a structured certification to a company."""


class CertificationOut(CertificationBase):
    """Serialized certification record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    created_at: datetime


class ProjectBase(BaseModel):
    """Shared fields for company project experience."""

    title: str = Field(..., min_length=1, max_length=255)
    client_name: str | None = Field(None, max_length=255)
    client_sector: str | None = Field(None, max_length=100)
    domain: str | None = Field(None, max_length=150)
    contract_value: float | None = Field(None, ge=0)
    currency: str = Field("INR", min_length=3, max_length=10)
    start_date: date | None = None
    end_date: date | None = None
    status: ProjectStatus = "completed"
    location: str | None = Field(None, max_length=200)
    completion_certificate_available: bool = False
    summary: str | None = None
    technologies_used: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_dates(self) -> "ProjectBase":
        """Ensure project end date is not earlier than start date."""
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date.")
        return self


class ProjectCreate(ProjectBase):
    """Schema for adding a project to a company's track record."""


class ProjectOut(ProjectBase):
    """Serialized project experience record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    technologies_used: list[str] | None = None
    created_at: datetime


class ResourceBase(BaseModel):
    """Shared fields for company resources (workforce, equipment, facilities, partners)."""

    resource_type: ResourceType = "human"
    role_or_name: str = Field(..., min_length=1, max_length=200)
    count: int = Field(1, ge=1)
    skill_tags: list[str] = Field(default_factory=list)
    avg_experience_years: float | None = Field(None, ge=0)
    availability_pct: float = Field(100.0, ge=0.0, le=100.0)
    location: str | None = Field(None, max_length=200)


class ResourceCreate(ResourceBase):
    """Schema for adding an available resource to a company."""


class ResourceOut(ResourceBase):
    """Serialized company resource record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    skill_tags: list[str] | None = None
    created_at: datetime


class PastTenderOutcomeBase(BaseModel):
    """Shared fields for historical tender outcomes."""

    tender_title: str = Field(..., min_length=1, max_length=255)
    reference_number: str | None = Field(None, max_length=120)
    issuing_organization: str | None = Field(None, max_length=255)
    sector: str | None = Field(None, max_length=150)
    bid_amount: float | None = Field(None, ge=0)
    currency: str = Field("INR", min_length=3, max_length=10)
    outcome: TenderOutcomeType
    submission_date: date | None = None
    margin_pct: float | None = Field(None, ge=-100.0, le=100.0)
    notes: str | None = None


class PastTenderOutcomeCreate(PastTenderOutcomeBase):
    """Schema for recording a past tender outcome."""


class PastTenderOutcomeOut(PastTenderOutcomeBase):
    """Serialized past tender outcome record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    created_at: datetime


class CompanyBase(BaseModel):
    """Core Digital Twin fields shared across create and read schemas."""

    name: str = Field(..., min_length=1, max_length=255)
    registration_number: str | None = Field(None, max_length=120)
    industry: str | None = Field(None, max_length=150)

    # Legal & corporate identity
    legal_structure: str | None = Field(None, max_length=100)
    incorporation_year: int | None = Field(None, ge=1800, le=2100)
    tax_id: str | None = Field(None, max_length=100)
    is_blacklisted: bool = False
    headquarters_location: str | None = Field(None, max_length=255)
    website: str | None = Field(None, max_length=255)

    # Financial capacity
    annual_turnover: float | None = Field(None, ge=0)
    turnover_currency: str = Field("INR", min_length=3, max_length=10)
    annual_turnover_history: dict[str, float] | None = None
    net_worth: float | None = None
    liquid_assets: float | None = Field(None, ge=0)
    credit_limit: float | None = Field(None, ge=0)
    max_emd_capacity: float | None = Field(None, ge=0)
    profitability_margin_pct: float | None = Field(None, ge=-100.0, le=100.0)
    audited_financials_available: bool = False

    # Technical capabilities & experience
    years_of_experience: int | None = Field(None, ge=0)
    certifications: list[str] = Field(default_factory=list)
    capabilities: str | None = None
    technical_domains: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    service_offerings: list[str] = Field(default_factory=list)
    max_concurrent_projects: int | None = Field(None, ge=1)

    # Geographical capabilities
    operating_regions: list[str] = Field(default_factory=list)
    delivery_locations: list[str] = Field(default_factory=list)
    supports_onsite: bool = True
    supports_remote: bool = True

    # Past tender performance counters
    past_tenders_participated: int = Field(0, ge=0)
    past_tenders_won: int = Field(0, ge=0)

    @model_validator(mode="after")
    def validate_performance_counts(self) -> "CompanyBase":
        """Ensure won tender count does not exceed total participated tenders."""
        if self.past_tenders_won > self.past_tenders_participated:
            raise ValueError("past_tenders_won cannot exceed past_tenders_participated.")
        return self


class CompanyCreate(CompanyBase):
    """Payload to create a Company Digital Twin with optional nested records."""

    certification_records: list[CertificationCreate] = Field(default_factory=list)
    projects: list[ProjectCreate] = Field(default_factory=list)
    resources: list[ResourceCreate] = Field(default_factory=list)
    past_tender_outcomes: list[PastTenderOutcomeCreate] = Field(default_factory=list)


class CompanyUpdate(BaseModel):
    """Partial update payload for a Company Digital Twin."""

    name: str | None = Field(None, min_length=1, max_length=255)
    registration_number: str | None = Field(None, max_length=120)
    industry: str | None = Field(None, max_length=150)

    legal_structure: str | None = Field(None, max_length=100)
    incorporation_year: int | None = Field(None, ge=1800, le=2100)
    tax_id: str | None = Field(None, max_length=100)
    is_blacklisted: bool | None = None
    headquarters_location: str | None = Field(None, max_length=255)
    website: str | None = Field(None, max_length=255)

    annual_turnover: float | None = Field(None, ge=0)
    turnover_currency: str | None = Field(None, min_length=3, max_length=10)
    annual_turnover_history: dict[str, float] | None = None
    net_worth: float | None = None
    liquid_assets: float | None = Field(None, ge=0)
    credit_limit: float | None = Field(None, ge=0)
    max_emd_capacity: float | None = Field(None, ge=0)
    profitability_margin_pct: float | None = Field(None, ge=-100.0, le=100.0)
    audited_financials_available: bool | None = None

    years_of_experience: int | None = Field(None, ge=0)
    certifications: list[str] | None = None
    capabilities: str | None = None
    technical_domains: list[str] | None = None
    tech_stack: list[str] | None = None
    service_offerings: list[str] | None = None
    max_concurrent_projects: int | None = Field(None, ge=1)

    operating_regions: list[str] | None = None
    delivery_locations: list[str] | None = None
    supports_onsite: bool | None = None
    supports_remote: bool | None = None

    past_tenders_participated: int | None = Field(None, ge=0)
    past_tenders_won: int | None = Field(None, ge=0)


class CompanyTwinSummaryOut(BaseModel):
    """Readiness score and computed capability aggregates for a Company Digital Twin."""

    completeness_score: float
    readiness_status: str
    dimension_scores: dict[str, float]
    missing_sections: list[str]
    all_certifications: list[str]
    active_certifications_count: int
    total_projects_count: int
    completed_projects_count: int
    total_completed_contract_value: float
    max_single_project_value: float
    total_resource_headcount: int
    total_past_tenders: int
    won_past_tenders: int
    win_rate_pct: float | None


class CompanyOut(BaseModel):
    """Summary representation of a Company Digital Twin."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    registration_number: str | None
    industry: str | None
    legal_structure: str | None
    headquarters_location: str | None
    annual_turnover: float | None
    turnover_currency: str
    years_of_experience: int | None
    is_blacklisted: bool
    completeness_score: float
    readiness_status: str
    created_at: datetime
    updated_at: datetime


class CompanyDetailOut(CompanyBase):
    """Full Company Digital Twin representation including sub-resources and summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    certifications: list[str] | None = None
    technical_domains: list[str] | None = None
    tech_stack: list[str] | None = None
    service_offerings: list[str] | None = None
    operating_regions: list[str] | None = None
    delivery_locations: list[str] | None = None
    certification_records: list[CertificationOut] = Field(default_factory=list)
    projects: list[ProjectOut] = Field(default_factory=list)
    resources: list[ResourceOut] = Field(default_factory=list)
    past_tender_outcomes: list[PastTenderOutcomeOut] = Field(default_factory=list)
    twin_summary: CompanyTwinSummaryOut
    created_at: datetime
    updated_at: datetime


class CompanyListOut(BaseModel):
    """Paginated list of Company Digital Twins."""

    total: int
    items: list[CompanyOut]
