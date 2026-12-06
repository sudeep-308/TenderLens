"""End-to-end integration tests for Phase 3 (Auth, RBAC, Dashboard, Full Pipeline & PDF Reports)."""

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
    """Provide an isolated FastAPI TestClient for Phase 3 E2E validation."""
    db_path = tmp_path / "test_phase3_e2e.db"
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


def _register_and_headers(
    client: TestClient,
    *,
    full_name: str,
    email: str,
    password: str,
    role: str,
) -> tuple[dict[str, str], dict]:
    """Register a user and return Bearer headers + response payload."""
    res = client.post(
        "/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "role": role,
        },
    )
    assert res.status_code == 201
    body = res.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def test_authentication_and_rbac_enforcement(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify JWT registration, login, /auth/me, and RBAC permission boundaries."""
    # Unauthenticated /auth/me must return 401
    assert client.get("/auth/me").status_code == 401

    admin_headers, _ = _register_and_headers(
        client,
        full_name="Admin User",
        email="admin@tenderlens.test",
        password="Password123!",
        role="admin",
    )
    viewer_headers, viewer_user = _register_and_headers(
        client,
        full_name="Viewer User",
        email="viewer@tenderlens.test",
        password="Password123!",
        role="viewer",
    )
    analyst_headers, _ = _register_and_headers(
        client,
        full_name="Analyst User",
        email="analyst@tenderlens.test",
        password="Password123!",
        role="analyst",
    )

    # Login check
    login_res = client.post(
        "/auth/login",
        json={"email": "viewer@tenderlens.test", "password": "Password123!"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["role"] == "viewer"

    # Bad password returns 401
    bad_login = client.post(
        "/auth/login",
        json={"email": "viewer@tenderlens.test", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Viewer cannot create a company (403)
    viewer_create = client.post(
        "/companies/",
        headers=viewer_headers,
        json={"name": "Blocked Viewer Co"},
    )
    assert viewer_create.status_code == 403

    # Analyst can create a company, but cannot delete it (403)
    analyst_create = client.post(
        "/companies/",
        headers=analyst_headers,
        json={"name": "Analyst Created Co"},
    )
    assert analyst_create.status_code == 201
    comp_id = analyst_create.json()["id"]

    analyst_delete = client.delete(f"/companies/{comp_id}", headers=analyst_headers)
    assert analyst_delete.status_code == 403

    # Non-admin cannot access /auth/users
    assert client.get("/auth/users", headers=analyst_headers).status_code == 403

    # Admin can list users and upgrade viewer role
    users_res = client.get("/auth/users", headers=admin_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()) == 3

    patch_res = client.patch(
        f"/auth/users/{viewer_user['id']}/role",
        headers=admin_headers,
        json={"role": "bid_manager"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["role"] == "bid_manager"

    # Strict REQUIRE_AUTH mode blocks anonymous access to /tenders/
    monkeypatch.setattr(settings, "REQUIRE_AUTH", True)
    assert client.get("/tenders/").status_code == 401
    assert client.get("/tenders/", headers=admin_headers).status_code == 200


def test_complete_phase3_user_journey_and_pdf_report_download(client: TestClient) -> None:
    """Verify full SaaS workflow: Register -> Company Twin -> Upload PDF -> Decision -> Dashboard -> ReportLab PDF."""
    headers, _ = _register_and_headers(
        client,
        full_name="Bid Manager",
        email="manager@enterprise.com",
        password="SecurePass2026!",
        role="bid_manager",
    )

    # 1. Create Company Digital Twin
    company_res = client.post(
        "/companies/",
        headers=headers,
        json={
            "name": "Enterprise GovCloud Systems Ltd",
            "registration_number": "CIN-E2E-2026",
            "industry": "Cloud & GovTech",
            "legal_structure": "Private Limited",
            "tax_id": "29AABCE1234F1Z2",
            "headquarters_location": "Bengaluru, India",
            "annual_turnover": 300000000.0,
            "turnover_currency": "INR",
            "net_worth": 90000000.0,
            "liquid_assets": 40000000.0,
            "max_emd_capacity": 15000000.0,
            "profitability_margin_pct": 15.0,
            "audited_financials_available": True,
            "years_of_experience": 9,
            "certifications": ["ISO 27001", "ISO 9001"],
            "capabilities": "Cloud software architecture, REST API integration, information security, cybersecurity, and analytics.",
            "technical_domains": ["Cloud Infrastructure", "REST APIs", "Cybersecurity"],
            "tech_stack": ["Python", "FastAPI", "React", "PostgreSQL"],
            "operating_regions": ["India"],
            "delivery_locations": ["Bengaluru"],
            "past_tenders_participated": 8,
            "past_tenders_won": 6,
            "projects": [
                {
                    "title": "Digital Citizen Portal",
                    "contract_value": 55000000.0,
                    "currency": "INR",
                    "status": "completed",
                    "completion_certificate_available": True,
                }
            ],
            "resources": [
                {
                    "resource_type": "human",
                    "role_or_name": "Full Stack & Cloud Engineers",
                    "count": 20,
                    "availability_pct": 90.0,
                }
            ],
        },
    )
    assert company_res.status_code == 201
    company_id = company_res.json()["id"]

    # 2. Upload RFP PDF
    pdf_bytes = _build_test_pdf(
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
    upload_res = client.post(
        "/tenders/upload",
        headers=headers,
        data={"title": "Smart Governance Cloud RFP", "reference_number": "RFP-SGC-2026"},
        files={"file": ("smart_gov_rfp.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_res.status_code == 201
    tender_id = upload_res.json()["id"]
    assert upload_res.json()["requirement_summary"]["total"] >= 4

    # 3. Run full Decision Intelligence
    decision_res = client.post(
        "/analysis/decision",
        headers=headers,
        json={"tender_id": tender_id, "company_id": company_id},
    )
    assert decision_res.status_code == 200
    report = decision_res.json()
    analysis_id = report["analysis_id"]
    assert report["decision"]["recommendation"] == "BID"
    assert report["eligibility"]["eligibility_status"] == "PASS"
    assert report["risks"]["total_risks"] >= 0
    assert report["competitiveness"]["competitiveness_score"] >= 70.0
    assert report["explanation"]["executive_narrative"]

    # 4. Verify persisted history & detail retrieval
    hist_res = client.get("/analysis/history", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 1
    assert hist_res.json()[0]["analysis_id"] == analysis_id

    hist_detail_res = client.get(f"/analysis/history/{analysis_id}", headers=headers)
    assert hist_detail_res.status_code == 200
    assert hist_detail_res.json()["decision"]["recommendation"] == "BID"

    # 5. Verify Enterprise Dashboard Overview
    dash_res = client.get("/dashboard/overview", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["kpis"]["total_tenders"] == 1
    assert dash["kpis"]["total_companies"] == 1
    assert dash["kpis"]["total_analyses"] == 1
    assert dash["kpis"]["bid_count"] == 1
    assert len(dash["recent_analyses"]) == 1

    # 6. Download ReportLab PDF Decision Report
    pdf_res = client.get(f"/analysis/reports/{analysis_id}/download", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")
    assert len(pdf_res.content) > 1500

    # Also test direct PDF generation route
    direct_pdf_res = client.get(
        f"/analysis/tenders/{tender_id}/report/pdf?company_id={company_id}",
        headers=headers,
    )
    assert direct_pdf_res.status_code == 200
    assert direct_pdf_res.content.startswith(b"%PDF-")
