"""Pydantic schemas for Phase 2 decision intelligence and eligibility analysis."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

EligibilityVerdict = Literal["PASS", "FAIL", "REVIEW"]


class EligibilityRequest(BaseModel):
    """Input payload to evaluate a company against a tender's extracted requirements."""

    tender_id: int = Field(..., ge=1)
    company_id: int = Field(..., ge=1)


class RequirementAssessmentOut(BaseModel):
    """Detailed assessment of a single tender requirement against the Company Digital Twin."""

    requirement_id: int
    category: str
    title: str
    description: str
    page_number: int | None = None
    mandatory: bool
    rule_matched: str
    status: EligibilityVerdict
    expected_requirement: str
    company_evidence: str | None = None
    missing_evidence: list[str] = Field(default_factory=list)
    explanation: str


class EligibilitySummaryStatsOut(BaseModel):
    """Aggregated counts across evaluated requirements."""

    total_requirements: int
    mandatory_requirements: int
    optional_requirements: int
    passed_count: int
    failed_count: int
    review_count: int
    mandatory_passed: int
    mandatory_failed: int
    mandatory_review: int


class EligibilityReportOut(BaseModel):
    """Complete explainable Eligibility Assessment Report."""

    tender_id: int
    tender_title: str
    company_id: int
    company_name: str
    eligibility_status: EligibilityVerdict
    eligibility_score: float
    company_twin_completeness: float
    company_readiness_status: str
    summary: EligibilitySummaryStatsOut
    blocking_issues: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    executive_summary: str
    requirement_assessments: list[RequirementAssessmentOut] = Field(default_factory=list)
    evaluated_at: datetime
