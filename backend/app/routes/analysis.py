"""Phase 2 decision-intelligence analysis endpoints (starting with Eligibility Assessment)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database.connection import get_db
from ..routes.company import _get_company_or_404
from ..routes.tender import _get_tender_or_404
from ..schemas.analysis import EligibilityReportOut, EligibilityRequest
from ..services.eligibility_engine import assess_company_eligibility

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.post(
    "/eligibility",
    response_model=EligibilityReportOut,
    summary="Assess company eligibility for a tender",
)
def run_eligibility_assessment(
    payload: EligibilityRequest,
    db: Session = Depends(get_db),
) -> EligibilityReportOut:
    """Compare a Company Digital Twin against all extracted requirements of a tender."""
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
    db: Session = Depends(get_db),
) -> EligibilityReportOut:
    """Convenience endpoint to run eligibility assessment via tender path parameter."""
    tender = _get_tender_or_404(tender_id, db)
    company = _get_company_or_404(company_id, db)
    report = assess_company_eligibility(company=company, tender=tender)
    return EligibilityReportOut(**report)
