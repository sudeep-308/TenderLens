"""Tests for Phase 2 Decision Intelligence Engines (Risk, Competitiveness, Decision, AI Explainer)."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.config import settings
from backend.app.database.connection import Base, get_db
from backend.app.main import app
from backend.tests.test_phase1 import _build_test_pdf


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Provide an isolated FastAPI TestClient for Phase 2 engine tests."""
    db_path = tmp_path / "test_phase2_engines.db"
    upload_dir = tmp_path / "uploads"
    reports_dir = tmp_path / "reports"
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr(settings, "REPORTS_DIR", str(reports_dir))

    test_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def _create_risky_tender(client: TestClient) -> int:
    """Upload a tender containing turnover, EMD, SLA, and contractual risk clauses."""
    pdf_bytes = _build_test_pdf(
        [
            [
                "1. The bidder must have a minimum annual turnover of INR 10 crore in the last 3 years.",
                "2. Earnest Money Deposit (EMD) of INR 5 lakh shall be submitted as a bank guarantee.",
                "3. Liquidated damages and penalty up to 10% apply for delayed delivery within 30 days.",
            ],
            [
                "4. The bidder must hold an active ISO 27001 certification and 5 years of experience in similar work.",
                "5. The cloud software architecture must provide REST API integration and 24x7 support.",
                "6. Unlimited liability and termination for convenience clauses govern the master contract.",
            ],
        ]
    )
    res = client.post(
        "/tenders/upload",
        data={"title": "National Cloud Infrastructure RFP"},
        files={"file": ("cloud_rfp.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_risk_competitiveness_and_bid_decision_for_strong_company(client: TestClient) -> None:
    """Strong Company Digital Twin should receive BID on clean RFP and detect contractual risks on risky RFP."""
    risky_tender_id = _create_risky_tender(client)

    clean_pdf = _build_test_pdf(
        [
            [
                "1. The bidder must have a minimum annual turnover of INR 10 crore in the last 3 years.",
                "2. Earnest Money Deposit (EMD) of INR 5 lakh shall be submitted as a bank guarantee.",
            ],
            [
                "3. The bidder must be a registered company with at least 5 years of experience in similar work.",
                "4. The bidder must hold an active ISO 27001 certification for information security.",
                "5. The proposed cloud software architecture must support REST API integration.",
            ],
        ]
    )
    clean_res = client.post(
        "/tenders/upload",
        data={"title": "Clean Citizen Portal RFP"},
        files={"file": ("clean_rfp.pdf", clean_pdf, "application/pdf")},
    )
    assert clean_res.status_code == 201
    clean_tender_id = clean_res.json()["id"]

    comp_res = client.post(
        "/companies/",
        json={
            "name": "Apex Enterprise Cloud Ltd",
            "registration_number": "CIN-STRONG-01",
            "legal_structure": "Private Limited",
            "tax_id": "29AABCA9999F1Z5",
            "headquarters_location": "Bengaluru, India",
            "annual_turnover": 350000000.0,
            "turnover_currency": "INR",
            "net_worth": 110000000.0,
            "liquid_assets": 45000000.0,
            "max_emd_capacity": 20000000.0,
            "profitability_margin_pct": 16.0,
            "audited_financials_available": True,
            "years_of_experience": 11,
            "certifications": ["ISO 27001", "ISO 9001"],
            "capabilities": "Enterprise cloud software architecture, REST API integration, information security, and 24x7 managed services.",
            "technical_domains": ["Cloud Infrastructure", "Cybersecurity", "REST APIs"],
            "tech_stack": ["Python", "PostgreSQL", "Kubernetes"],
            "operating_regions": ["India"],
            "delivery_locations": ["Bengaluru"],
            "past_tenders_participated": 10,
            "past_tenders_won": 7,
            "projects": [
                {
                    "title": "National Portal Cloud Migration",
                    "contract_value": 80000000.0,
                    "currency": "INR",
                    "status": "completed",
                    "completion_certificate_available": True,
                }
            ],
            "resources": [
                {
                    "resource_type": "human",
                    "role_or_name": "Cloud & DevOps Engineers",
                    "count": 25,
                    "availability_pct": 85.0,
                }
            ],
        },
    )
    assert comp_res.status_code == 201
    company_id = comp_res.json()["id"]

    # Risky RFP triggers contractual risk register entries
    risk_res = client.post("/analysis/risks", json={"tender_id": risky_tender_id, "company_id": company_id})
    assert risk_res.status_code == 200
    risk_data = risk_res.json()
    assert risk_data["total_risks"] >= 2
    assert "contractual" in risk_data["category_breakdown"]
    assert any(r["category"] == "contractual" for r in risk_data["risk_register"])

    # Clean RFP achieves high competitiveness and BID recommendation
    comp_eval_res = client.post(
        "/analysis/competitiveness",
        json={"tender_id": clean_tender_id, "company_id": company_id},
    )
    assert comp_eval_res.status_code == 200
    comp_data = comp_eval_res.json()
    assert comp_data["competitiveness_score"] >= 65.0
    assert len(comp_data["dimension_breakdown"]) == 6
    assert comp_data["pricing_intelligence"]["recommended_margin_pct"] > 0

    decision_res = client.post(
        "/analysis/decision",
        json={"tender_id": clean_tender_id, "company_id": company_id},
    )
    assert decision_res.status_code == 200
    full = decision_res.json()
    assert full["decision"]["recommendation"] == "BID"
    assert full["decision"]["confidence_score"] >= 70.0
    assert len(full["explanation"]["evidence_citations"]) >= 3
    assert full["explanation"]["generation_mode"] in ("deterministic_grounded", "llm_grounded")


def test_disqualified_company_receives_no_bid_regardless_of_profile(client: TestClient) -> None:
    """Blacklisted or mandatory-failing company must receive NO-BID."""
    tender_id = _create_risky_tender(client)
    comp_res = client.post(
        "/companies/",
        json={
            "name": "Disqualified Systems Inc",
            "is_blacklisted": True,
            "annual_turnover": 500000000.0,
            "years_of_experience": 15,
            "certifications": ["ISO 27001"],
        },
    )
    company_id = comp_res.json()["id"]

    decision_res = client.get(f"/analysis/tenders/{tender_id}/decision?company_id={company_id}")
    assert decision_res.status_code == 200
    full = decision_res.json()
    assert full["decision"]["recommendation"] == "NO-BID"
    assert full["eligibility"]["eligibility_status"] == "FAIL"
    assert full["competitiveness"]["competitiveness_score"] == 0.0


def test_incomplete_company_triggers_review_required(client: TestClient) -> None:
    """Company missing mandatory evidence should receive REVIEW_REQUIRED."""
    pdf_bytes = _build_test_pdf(
        [
            [
                "1. The bidder must have a minimum annual turnover of INR 5 crore.",
                "2. Valid GST and PAN tax registration must be submitted.",
            ]
        ]
    )
    tender_res = client.post(
        "/tenders/upload",
        data={"title": "Review Gate RFP"},
        files={"file": ("review.pdf", pdf_bytes, "application/pdf")},
    )
    tender_id = tender_res.json()["id"]

    comp_res = client.post("/companies/", json={"name": "Sparse Twin Corp"})
    company_id = comp_res.json()["id"]

    decision_res = client.post("/analysis/decision", json={"tender_id": tender_id, "company_id": company_id})
    assert decision_res.status_code == 200
    assert decision_res.json()["decision"]["recommendation"] == "REVIEW_REQUIRED"
