"""Pydantic schemas for the Phase 3 Enterprise Dashboard overview."""

from datetime import datetime
from pydantic import BaseModel, Field


class DashboardKPIs(BaseModel):
    """Top-level platform metrics."""

    total_tenders: int
    total_companies: int
    total_analyses: int
    bid_count: int
    no_bid_count: int
    review_required_count: int
    avg_eligibility_score: float
    avg_risk_score: float
    avg_competitiveness_score: float


class CategoryCountItem(BaseModel):
    """Label/count pair for charts."""

    name: str
    count: int


class RecentAnalysisSummary(BaseModel):
    """Compact saved analysis row for dashboard tables and charts."""

    analysis_id: int
    tender_id: int
    tender_title: str
    company_id: int
    company_name: str
    eligibility_status: str
    eligibility_score: float
    overall_risk_score: float
    risk_level: str
    competitiveness_score: float
    recommendation: str
    confidence_score: float
    created_at: datetime


class RecentTenderItem(BaseModel):
    """Compact tender item for dashboard activity feed."""

    id: int
    title: str
    reference_number: str | None = None
    issuing_organization: str | None = None
    total_pages: int
    requirements_count: int
    status: str
    created_at: datetime


class CompanyOverviewItem(BaseModel):
    """Compact Company Digital Twin item for dashboard."""

    id: int
    name: str
    industry: str | None = None
    completeness_score: float
    readiness_status: str
    win_rate_pct: float | None = None
    annual_turnover: float | None = None
    turnover_currency: str


class DashboardOverviewOut(BaseModel):
    """Complete enterprise dashboard payload."""

    kpis: DashboardKPIs
    recommendation_distribution: list[CategoryCountItem] = Field(default_factory=list)
    requirement_category_distribution: list[CategoryCountItem] = Field(default_factory=list)
    recent_analyses: list[RecentAnalysisSummary] = Field(default_factory=list)
    recent_tenders: list[RecentTenderItem] = Field(default_factory=list)
    companies: list[CompanyOverviewItem] = Field(default_factory=list)
