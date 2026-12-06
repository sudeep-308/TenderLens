"""Enterprise Dashboard aggregation endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.security import get_optional_current_user
from ..database.connection import get_db
from ..models.analysis_record import TenderAnalysisRecord
from ..models.company import Company
from ..models.requirement import Requirement
from ..models.tender import Tender
from ..models.user import User
from ..schemas.dashboard import (
    CategoryCountItem,
    CompanyOverviewItem,
    DashboardKPIs,
    DashboardOverviewOut,
    RecentAnalysisSummary,
    RecentTenderItem,
)
from ..services.company_twin import build_company_twin_summary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewOut, summary="Get enterprise dashboard metrics")
def get_dashboard_overview(
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> DashboardOverviewOut:
    """Aggregate company readiness, tender statistics, requirement breakdown, and recent bid decisions."""
    tenders = db.query(Tender).order_by(Tender.created_at.desc(), Tender.id.desc()).all()
    companies = db.query(Company).order_by(Company.created_at.desc(), Company.id.desc()).all()
    analyses = (
        db.query(TenderAnalysisRecord)
        .order_by(TenderAnalysisRecord.created_at.desc(), TenderAnalysisRecord.id.desc())
        .all()
    )
    requirements = db.query(Requirement).all()

    tender_map = {t.id: t for t in tenders}
    company_map = {c.id: c for c in companies}

    bid_count = sum(1 for a in analyses if a.recommendation == "BID")
    no_bid_count = sum(1 for a in analyses if a.recommendation == "NO-BID")
    review_count = sum(1 for a in analyses if a.recommendation == "REVIEW_REQUIRED")

    total_analyses = len(analyses)
    avg_elig = (
        round(sum(a.eligibility_score for a in analyses) / total_analyses, 1)
        if total_analyses
        else 0.0
    )
    avg_risk = (
        round(sum(a.overall_risk_score for a in analyses) / total_analyses, 1)
        if total_analyses
        else 0.0
    )
    avg_comp = (
        round(sum(a.competitiveness_score for a in analyses) / total_analyses, 1)
        if total_analyses
        else 0.0
    )

    kpis = DashboardKPIs(
        total_tenders=len(tenders),
        total_companies=len(companies),
        total_analyses=total_analyses,
        bid_count=bid_count,
        no_bid_count=no_bid_count,
        review_required_count=review_count,
        avg_eligibility_score=avg_elig,
        avg_risk_score=avg_risk,
        avg_competitiveness_score=avg_comp,
    )

    recommendation_distribution = [
        CategoryCountItem(name="BID", count=bid_count),
        CategoryCountItem(name="REVIEW REQUIRED", count=review_count),
        CategoryCountItem(name="NO-BID", count=no_bid_count),
    ]

    req_counts = {"financial": 0, "technical": 0, "eligibility": 0}
    for req in requirements:
        if req.category in req_counts:
            req_counts[req.category] += 1
    requirement_category_distribution = [
        CategoryCountItem(name=cat.title(), count=count)
        for cat, count in req_counts.items()
    ]

    recent_analyses = [
        RecentAnalysisSummary(
            analysis_id=item.id,
            tender_id=item.tender_id,
            tender_title=tender_map[item.tender_id].title if item.tender_id in tender_map else f"Tender #{item.tender_id}",
            company_id=item.company_id,
            company_name=company_map[item.company_id].name if item.company_id in company_map else f"Company #{item.company_id}",
            eligibility_status=item.eligibility_status,
            eligibility_score=item.eligibility_score,
            overall_risk_score=item.overall_risk_score,
            risk_level=item.risk_level,
            competitiveness_score=item.competitiveness_score,
            recommendation=item.recommendation,
            confidence_score=item.confidence_score,
            created_at=item.created_at,
        )
        for item in analyses[:8]
    ]

    recent_tenders = [
        RecentTenderItem(
            id=t.id,
            title=t.title,
            reference_number=t.reference_number,
            issuing_organization=t.issuing_organization,
            total_pages=t.total_pages,
            requirements_count=len(t.requirements or []),
            status=t.status,
            created_at=t.created_at,
        )
        for t in tenders[:6]
    ]

    company_items: list[CompanyOverviewItem] = []
    for comp in companies[:8]:
        twin = build_company_twin_summary(comp)
        company_items.append(
            CompanyOverviewItem(
                id=comp.id,
                name=comp.name,
                industry=comp.industry,
                completeness_score=twin["completeness_score"],
                readiness_status=twin["readiness_status"],
                win_rate_pct=twin["win_rate_pct"],
                annual_turnover=comp.annual_turnover,
                turnover_currency=comp.turnover_currency,
            )
        )

    return DashboardOverviewOut(
        kpis=kpis,
        recommendation_distribution=recommendation_distribution,
        requirement_category_distribution=requirement_category_distribution,
        recent_analyses=recent_analyses,
        recent_tenders=recent_tenders,
        companies=company_items,
    )
