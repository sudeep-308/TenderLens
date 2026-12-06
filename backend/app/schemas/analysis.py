"""Pydantic schemas for Phase 2 & Phase 3 decision intelligence analyses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

EligibilityVerdict = Literal["PASS", "FAIL", "REVIEW"]
RiskSeverity = Literal["low", "medium", "high", "critical"]
BidRecommendation = Literal["BID", "NO-BID", "REVIEW_REQUIRED"]


class AnalysisRequest(BaseModel):
    """Input payload to evaluate a company against a tender."""

    tender_id: int = Field(..., ge=1)
    company_id: int = Field(..., ge=1)


# Backwards-compatible alias
EligibilityRequest = AnalysisRequest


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


class RiskItemOut(BaseModel):
    """Single identified risk factor with severity and mitigation."""

    category: str
    title: str
    description: str
    likelihood: str
    impact: str
    severity: RiskSeverity
    risk_score: float
    mitigation: str
    evidence_reference: str
    page_number: int | None = None


class RiskCategoryStatsOut(BaseModel):
    """Aggregated risk stats for one category."""

    count: int
    max_score: float
    avg_score: float
    highest_severity: RiskSeverity


class RiskSeverityCountsOut(BaseModel):
    """Count of risk items by severity."""

    critical: int
    high: int
    medium: int
    low: int


class RiskReportOut(BaseModel):
    """Complete Risk Analysis Report."""

    tender_id: int
    tender_title: str
    company_id: int
    company_name: str
    overall_risk_score: float
    overall_risk_level: RiskSeverity
    total_risks: int
    severity_counts: RiskSeverityCountsOut
    category_breakdown: dict[str, RiskCategoryStatsOut]
    risk_register: list[RiskItemOut] = Field(default_factory=list)
    top_mitigations: list[str] = Field(default_factory=list)
    evaluated_at: datetime


class CompetitivenessDimensionOut(BaseModel):
    """Single weighted competitiveness dimension."""

    dimension: str
    label: str
    weight: float
    score: float
    weighted_contribution: float


class PricingIntelligenceOut(BaseModel):
    """Recommended pricing posture and margin guidance."""

    estimated_contract_value: float | None = None
    currency: str
    recommended_margin_pct: float
    pricing_posture: str
    historical_win_rate_pct: float | None = None
    historical_sample_size: int


class CompetitivenessReportOut(BaseModel):
    """Complete Bid Competitiveness & Pricing Report."""

    tender_id: int
    tender_title: str
    company_id: int
    company_name: str
    competitiveness_score: float
    competitive_tier: str
    win_probability_pct: float
    dimension_breakdown: list[CompetitivenessDimensionOut] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    pricing_intelligence: PricingIntelligenceOut
    evaluated_at: datetime


class DecisionFactorOut(BaseModel):
    """Weighted pillar contributing to the Bid/No-Bid decision."""

    factor: str
    weight: float
    score: float
    weighted_contribution: float
    status: str


class HistoricalCalibrationOut(BaseModel):
    """Historical bidding calibration context."""

    past_tenders_analyzed: int
    historical_win_rate_pct: float | None = None
    avg_winning_margin_pct: float | None = None
    calibration_note: str


class BidDecisionOut(BaseModel):
    """Consolidated Bid / No-Bid recommendation."""

    tender_id: int
    tender_title: str
    company_id: int
    company_name: str
    recommendation: BidRecommendation
    confidence_score: float
    composite_bid_index: float
    eligibility_status: EligibilityVerdict
    eligibility_score: float
    overall_risk_score: float
    overall_risk_level: RiskSeverity
    competitiveness_score: float
    win_probability_pct: float
    decision_factors: list[DecisionFactorOut] = Field(default_factory=list)
    key_reasons: list[str] = Field(default_factory=list)
    conditions_to_win: list[str] = Field(default_factory=list)
    historical_calibration: HistoricalCalibrationOut
    evaluated_at: datetime


class EvidenceCitationOut(BaseModel):
    """Traceable link between a decision finding and tender/company evidence."""

    topic: str
    pillar: str
    reference: str
    quote_or_metric: str
    impact: str


class AIExplanationOut(BaseModel):
    """Grounded AI narrative explanation and evidence citations."""

    generation_mode: str
    executive_narrative: str
    eligibility_explanation: str
    risk_explanation: str
    competitiveness_explanation: str
    recommendation_rationale: str
    evidence_citations: list[EvidenceCitationOut] = Field(default_factory=list)


class FullDecisionReportOut(BaseModel):
    """Unified Phase 2/3 Decision Intelligence payload persisted in the database."""

    analysis_id: int
    decision: BidDecisionOut
    eligibility: EligibilityReportOut
    risks: RiskReportOut
    competitiveness: CompetitivenessReportOut
    explanation: AIExplanationOut
    report_download_url: str


class AnalysisHistoryItemOut(BaseModel):
    """Summary row for saved tender decision analyses."""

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
    estimated_bid_value: float | None = None
    recommended_margin_pct: float | None = None
    created_at: datetime
