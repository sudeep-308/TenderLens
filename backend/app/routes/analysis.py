"""Phase 2 & Phase 3 decision-intelligence endpoints (Eligibility, Risk, Competitiveness, Decision, AI Explanation & PDF Reports)."""

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from ..config import settings
from ..core.security import WRITE_ROLES, enforce_optional_roles, get_optional_current_user
from ..database.connection import get_db
from ..models.analysis_record import TenderAnalysisRecord
from ..models.company import Company
from ..models.tender import Tender
from ..models.user import User
from ..routes.company import _get_company_or_404
from ..routes.tender import _get_tender_or_404
from ..schemas.analysis import (
    AIExplanationOut,
    AnalysisHistoryItemOut,
    AnalysisRequest,
    BidDecisionOut,
    CompetitivenessReportOut,
    EligibilityReportOut,
    FullDecisionReportOut,
    RiskReportOut,
)
from ..services.ai_explainer import generate_ai_explanation
from ..services.competitiveness_engine import analyze_competitiveness
from ..services.decision_engine import generate_bid_decision
from ..services.eligibility_engine import assess_company_eligibility
from ..services.report_generator import build_decision_report_pdf_bytes, save_decision_report_pdf
from ..services.risk_engine import analyze_tender_risks

router = APIRouter(prefix="/analysis", tags=["Analysis"])


def _run_and_persist_full_decision(
    *,
    tender: Tender,
    company: Company,
    db: Session,
    user: User | None,
) -> FullDecisionReportOut:
    """Execute the full Phase 2 decision intelligence pipeline and persist a snapshot."""
    eligibility_raw = assess_company_eligibility(company=company, tender=tender)
    risks_raw = analyze_tender_risks(
        company=company, tender=tender, eligibility_report=eligibility_raw
    )
    competitiveness_raw = analyze_competitiveness(
        company=company, tender=tender, eligibility_report=eligibility_raw
    )
    decision_raw = generate_bid_decision(
        company=company,
        tender=tender,
        eligibility_report=eligibility_raw,
        risk_report=risks_raw,
        competitiveness_report=competitiveness_raw,
    )
    explanation_raw = generate_ai_explanation(
        decision=decision_raw,
        eligibility=eligibility_raw,
        risks=risks_raw,
        competitiveness=competitiveness_raw,
    )

    eligibility_out = EligibilityReportOut(**eligibility_raw)
    risks_out = RiskReportOut(**risks_raw)
    competitiveness_out = CompetitivenessReportOut(**competitiveness_raw)
    decision_out = BidDecisionOut(**decision_raw)
    explanation_out = AIExplanationOut(**explanation_raw)

    serialized_payload: dict[str, Any] = {
        "decision": decision_out.model_dump(mode="json"),
        "eligibility": eligibility_out.model_dump(mode="json"),
        "risks": risks_out.model_dump(mode="json"),
        "competitiveness": competitiveness_out.model_dump(mode="json"),
        "explanation": explanation_out.model_dump(mode="json"),
    }

    pricing = competitiveness_raw["pricing_intelligence"]
    record = TenderAnalysisRecord(
        tender_id=tender.id,
        company_id=company.id,
        created_by_user_id=user.id if user else None,
        eligibility_status=decision_raw["eligibility_status"],
        eligibility_score=decision_raw["eligibility_score"],
        overall_risk_score=decision_raw["overall_risk_score"],
        risk_level=decision_raw["overall_risk_level"],
        competitiveness_score=decision_raw["competitiveness_score"],
        recommendation=decision_raw["recommendation"],
        confidence_score=decision_raw["confidence_score"],
        estimated_bid_value=pricing.get("estimated_contract_value"),
        recommended_margin_pct=pricing.get("recommended_margin_pct"),
        analysis_payload=serialized_payload,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return FullDecisionReportOut(
        analysis_id=record.id,
        decision=decision_out,
        eligibility=eligibility_out,
        risks=risks_out,
        competitiveness=competitiveness_out,
        explanation=explanation_out,
        report_download_url=f"/analysis/reports/{record.id}/download",
    )


@router.post(
    "/eligibility",
    response_model=EligibilityReportOut,
    summary="Assess company eligibility for a tender",
)
def run_eligibility_assessment(
    payload: AnalysisRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> EligibilityReportOut:
    """Compare a Company Digital Twin against all extracted requirements of a tender."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    tender = _get_tender_or_404(payload.tender_id, db)
    company = _get_company_or_404(payload.company_id, db)
    report = assess_company_eligibility(company=company, tender=tender)
    return EligibilityReportOut(**report)


@router.get(
    "/tenders/{tender_id}/eligibility",
    response_model=EligibilityReportOut,
    summary="Assess company eligibility for a tender (GET shortcut)",
)
def get_tender_eligibility_assessment(
    tender_id: int,
    company_id: int = Query(..., ge=1, description="Company Digital Twin ID to evaluate"),
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> EligibilityReportOut:
    """Convenience endpoint to run eligibility assessment via tender path parameter."""
    tender = _get_tender_or_404(tender_id, db)
    company = _get_company_or_404(company_id, db)
    report = assess_company_eligibility(company=company, tender=tender)
    return EligibilityReportOut(**report)


@router.post(
    "/risks",
    response_model=RiskReportOut,
    summary="Analyze tender risks for a company",
)
def run_risk_analysis(
    payload: AnalysisRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> RiskReportOut:
    """Identify financial, contractual, technical, operational, compliance, and delivery risks."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    tender = _get_tender_or_404(payload.tender_id, db)
    company = _get_company_or_404(payload.company_id, db)
    report = analyze_tender_risks(company=company, tender=tender)
    return RiskReportOut(**report)


@router.get(
    "/tenders/{tender_id}/risks",
    response_model=RiskReportOut,
    summary="Analyze tender risks (GET shortcut)",
)
def get_tender_risks(
    tender_id: int,
    company_id: int = Query(..., ge=1),
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> RiskReportOut:
    """Convenience GET endpoint for risk assessment."""
    tender = _get_tender_or_404(tender_id, db)
    company = _get_company_or_404(company_id, db)
    report = analyze_tender_risks(company=company, tender=tender)
    return RiskReportOut(**report)


@router.post(
    "/competitiveness",
    response_model=CompetitivenessReportOut,
    summary="Evaluate bid competitiveness and pricing posture",
)
def run_competitiveness_analysis(
    payload: AnalysisRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> CompetitivenessReportOut:
    """Compute weighted multi-dimensional competitiveness and margin guidance."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    tender = _get_tender_or_404(payload.tender_id, db)
    company = _get_company_or_404(payload.company_id, db)
    report = analyze_competitiveness(company=company, tender=tender)
    return CompetitivenessReportOut(**report)


@router.get(
    "/tenders/{tender_id}/competitiveness",
    response_model=CompetitivenessReportOut,
    summary="Evaluate bid competitiveness (GET shortcut)",
)
def get_tender_competitiveness(
    tender_id: int,
    company_id: int = Query(..., ge=1),
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> CompetitivenessReportOut:
    """Convenience GET endpoint for bid competitiveness."""
    tender = _get_tender_or_404(tender_id, db)
    company = _get_company_or_404(company_id, db)
    report = analyze_competitiveness(company=company, tender=tender)
    return CompetitivenessReportOut(**report)


@router.post(
    "/decision",
    response_model=FullDecisionReportOut,
    summary="Run full Decision Intelligence & persist Bid/No-Bid report",
)
def run_full_decision_analysis(
    payload: AnalysisRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> FullDecisionReportOut:
    """Run Eligibility, Risk, Competitiveness, Bid/No-Bid Decision, and AI Explanation."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    tender = _get_tender_or_404(payload.tender_id, db)
    company = _get_company_or_404(payload.company_id, db)
    return _run_and_persist_full_decision(
        tender=tender,
        company=company,
        db=db,
        user=current_user,
    )


@router.get(
    "/tenders/{tender_id}/decision",
    response_model=FullDecisionReportOut,
    summary="Run full Decision Intelligence (GET shortcut)",
)
def get_tender_decision(
    tender_id: int,
    company_id: int = Query(..., ge=1),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> FullDecisionReportOut:
    """Run and persist full decision intelligence via GET query parameters."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    tender = _get_tender_or_404(tender_id, db)
    company = _get_company_or_404(company_id, db)
    return _run_and_persist_full_decision(
        tender=tender,
        company=company,
        db=db,
        user=current_user,
    )


@router.get(
    "/history",
    response_model=list[AnalysisHistoryItemOut],
    summary="List saved Bid/No-Bid decision analyses",
)
def list_analysis_history(
    tender_id: int | None = Query(None, ge=1),
    company_id: int | None = Query(None, ge=1),
    limit: int = Query(50, ge=1, le=200),
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> list[AnalysisHistoryItemOut]:
    """Return persisted decision analyses ordered from newest to oldest."""
    query = db.query(TenderAnalysisRecord)
    if tender_id is not None:
        query = query.filter(TenderAnalysisRecord.tender_id == tender_id)
    if company_id is not None:
        query = query.filter(TenderAnalysisRecord.company_id == company_id)

    records = (
        query.order_by(TenderAnalysisRecord.created_at.desc(), TenderAnalysisRecord.id.desc())
        .limit(limit)
        .all()
    )
    tenders = {t.id: t.title for t in db.query(Tender).all()}
    companies = {c.id: c.name for c in db.query(Company).all()}

    return [
        AnalysisHistoryItemOut(
            analysis_id=item.id,
            tender_id=item.tender_id,
            tender_title=tenders.get(item.tender_id, f"Tender #{item.tender_id}"),
            company_id=item.company_id,
            company_name=companies.get(item.company_id, f"Company #{item.company_id}"),
            eligibility_status=item.eligibility_status,
            eligibility_score=item.eligibility_score,
            overall_risk_score=item.overall_risk_score,
            risk_level=item.risk_level,
            competitiveness_score=item.competitiveness_score,
            recommendation=item.recommendation,
            confidence_score=item.confidence_score,
            estimated_bid_value=item.estimated_bid_value,
            recommended_margin_pct=item.recommended_margin_pct,
            created_at=item.created_at,
        )
        for item in records
    ]


@router.get(
    "/history/{analysis_id}",
    response_model=FullDecisionReportOut,
    summary="Retrieve a saved decision analysis snapshot",
)
def get_analysis_history_detail(
    analysis_id: int,
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> FullDecisionReportOut:
    """Return the full saved payload for a previous decision analysis."""
    record = (
        db.query(TenderAnalysisRecord)
        .filter(TenderAnalysisRecord.id == analysis_id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record {analysis_id} was not found.",
        )

    payload = record.analysis_payload
    return FullDecisionReportOut(
        analysis_id=record.id,
        decision=BidDecisionOut(**payload["decision"]),
        eligibility=EligibilityReportOut(**payload["eligibility"]),
        risks=RiskReportOut(**payload["risks"]),
        competitiveness=CompetitivenessReportOut(**payload["competitiveness"]),
        explanation=AIExplanationOut(**payload["explanation"]),
        report_download_url=f"/analysis/reports/{record.id}/download",
    )


@router.get(
    "/reports/{analysis_id}/download",
    summary="Download PDF decision report for a saved analysis",
)
def download_saved_report_pdf(
    analysis_id: int,
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate (or serve) a downloadable ReportLab PDF decision report."""
    record = (
        db.query(TenderAnalysisRecord)
        .filter(TenderAnalysisRecord.id == analysis_id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record {analysis_id} was not found.",
        )

    pdf_path = Path(record.report_path) if record.report_path else None
    if pdf_path and pdf_path.exists() and pdf_path.is_file():
        pdf_bytes = pdf_path.read_bytes()
    else:
        target = settings.reports_path / f"tenderlens_report_{record.id}.pdf"
        save_decision_report_pdf(record.analysis_payload, target)
        record.report_path = str(target)
        db.commit()
        pdf_bytes = target.read_bytes()

    filename = f"TenderLens_Decision_Report_{record.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/tenders/{tender_id}/report/pdf",
    summary="Generate and stream PDF decision report directly for a tender & company",
)
def download_tender_report_pdf_direct(
    tender_id: int,
    company_id: int = Query(..., ge=1),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Run full analysis if needed and return a ReportLab PDF directly."""
    tender = _get_tender_or_404(tender_id, db)
    company = _get_company_or_404(company_id, db)
    full_report = _run_and_persist_full_decision(
        tender=tender,
        company=company,
        db=db,
        user=current_user,
    )
    pdf_bytes = build_decision_report_pdf_bytes(full_report.model_dump(mode="json"))
    filename = f"TenderLens_Tender_{tender_id}_Company_{company_id}_Report.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
