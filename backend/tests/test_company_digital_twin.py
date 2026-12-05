"""Tests for Phase 2 Step 1: Company Digital Twin."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.database.connection import Base, get_db
from backend.app.main import app


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by an isolated SQLite database."""
    db_path = tmp_path / "test_company_twin.db"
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


def test_create_full_company_digital_twin_and_summary(client: TestClient) -> None:
    """Verify creating a complete Company Digital Twin computes readiness and aggregates."""
    payload = {
        "name": "Apex GovTech Solutions Pvt Ltd",
        "registration_number": "CIN-U72900KA2016PTC091234",
        "industry": "Enterprise Software & Smart Cities",
        "legal_structure": "Private Limited",
        "incorporation_year": 2016,
        "tax_id": "29AABCA1234F1Z5",
        "is_blacklisted": False,
        "headquarters_location": "Bengaluru, India",
        "annual_turnover": 250000000.0,
        "turnover_currency": "INR",
        "annual_turnover_history": {"2024": 210000000.0, "2025": 250000000.0},
        "net_worth": 85000000.0,
        "liquid_assets": 30000000.0,
        "credit_limit": 50000000.0,
        "max_emd_capacity": 15000000.0,
        "profitability_margin_pct": 14.5,
        "audited_financials_available": True,
        "years_of_experience": 9,
        "certifications": ["ISO 9001"],
        "capabilities": "Design and deployment of cloud-native citizen service platforms.",
        "technical_domains": ["Cloud Infrastructure", "REST APIs", "Cybersecurity"],
        "tech_stack": ["Python", "FastAPI", "PostgreSQL", "Kubernetes"],
        "service_offerings": ["System Integration", "Managed Cloud Operations"],
        "max_concurrent_projects": 6,
        "operating_regions": ["India", "Karnataka", "Maharashtra"],
        "delivery_locations": ["Bengaluru", "Pune"],
        "supports_onsite": True,
        "supports_remote": True,
        "certification_records": [
            {
                "name": "ISO 27001",
                "issuing_body": "BSI",
                "certificate_number": "IS-27001-9981",
                "valid_from": "2024-01-01",
                "valid_until": "2027-01-01",
                "is_active": True,
            }
        ],
        "projects": [
            {
                "title": "State Municipal Portal Modernization",
                "client_name": "Karnataka Urban Directorate",
                "client_sector": "government",
                "domain": "E-Governance",
                "contract_value": 45000000.0,
                "currency": "INR",
                "start_date": "2022-04-01",
                "end_date": "2024-03-31",
                "status": "completed",
                "location": "Bengaluru",
                "completion_certificate_available": True,
                "technologies_used": ["Python", "PostgreSQL"],
            },
            {
                "title": "Transit Analytics Platform",
                "client_name": "Metro Rail Corp",
                "client_sector": "public_sector",
                "domain": "Smart Mobility",
                "contract_value": 60000000.0,
                "currency": "INR",
                "status": "ongoing",
                "location": "Pune",
            },
        ],
        "resources": [
            {
                "resource_type": "human",
                "role_or_name": "Senior Backend Engineers",
                "count": 12,
                "skill_tags": ["Python", "FastAPI", "PostgreSQL"],
                "avg_experience_years": 6.5,
                "availability_pct": 80.0,
                "location": "Bengaluru",
            },
            {
                "resource_type": "human",
                "role_or_name": "Cloud Security Architects",
                "count": 3,
                "skill_tags": ["ISO 27001", "AWS"],
                "avg_experience_years": 9.0,
                "availability_pct": 100.0,
                "location": "Bengaluru",
            },
        ],
        "past_tender_outcomes": [
            {
                "tender_title": "Municipal Portal RFP",
                "issuing_organization": "Karnataka Urban Directorate",
                "sector": "government",
                "bid_amount": 45000000.0,
                "outcome": "won",
                "margin_pct": 15.0,
            },
            {
                "tender_title": "Smart Grid Billing RFP",
                "issuing_organization": "State Utility Board",
                "sector": "government",
                "bid_amount": 52000000.0,
                "outcome": "lost",
                "margin_pct": 12.0,
            },
        ],
    }

    res = client.post("/companies/", json=payload)
    assert res.status_code == 201
    data = res.json()

    assert data["name"] == "Apex GovTech Solutions Pvt Ltd"
    assert len(data["certification_records"]) == 1
    assert len(data["projects"]) == 2
    assert len(data["resources"]) == 2
    assert len(data["past_tender_outcomes"]) == 2

    summary = data["twin_summary"]
    assert summary["completeness_score"] == 100.0
    assert summary["readiness_status"] == "ready"
    assert summary["missing_sections"] == []
    assert set(summary["all_certifications"]) == {"ISO 9001", "ISO 27001"}
    assert summary["total_projects_count"] == 2
    assert summary["completed_projects_count"] == 1
    assert summary["total_completed_contract_value"] == 45000000.0
    assert summary["max_single_project_value"] == 45000000.0
    assert summary["total_resource_headcount"] == 15
    assert summary["total_past_tenders"] == 2
    assert summary["won_past_tenders"] == 1
    assert summary["win_rate_pct"] == 50.0


def test_incremental_digital_twin_updates_and_subresources(client: TestClient) -> None:
    """Verify minimal profile creation, PATCH updates, and child record add/delete."""
    create_res = client.post(
        "/companies/",
        json={"name": "Starter Infra LLP", "industry": "Civil & IT Infrastructure"},
    )
    assert create_res.status_code == 201
    company_id = create_res.json()["id"]
    assert create_res.json()["twin_summary"]["readiness_status"] == "incomplete"
    assert "financial_capacity" in create_res.json()["twin_summary"]["missing_sections"]

    patch_res = client.patch(
        f"/companies/{company_id}",
        json={
            "annual_turnover": 100000000.0,
            "net_worth": 35000000.0,
            "max_emd_capacity": 5000000.0,
            "audited_financials_available": True,
            "years_of_experience": 6,
            "headquarters_location": "Hyderabad, India",
            "operating_regions": ["Telangana", "Andhra Pradesh"],
            "capabilities": "Turnkey campus networking and surveillance.",
            "technical_domains": ["Networking", "CCTV"],
        },
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["twin_summary"]["dimension_scores"]["financial_capacity"] == 100.0

    cert_res = client.post(
        f"/companies/{company_id}/certifications",
        json={"name": "ISO 9001", "issuing_body": "TUV"},
    )
    assert cert_res.status_code == 201
    cert_id = cert_res.json()["id"]

    proj_res = client.post(
        f"/companies/{company_id}/projects",
        json={"title": "Campus Fiber Rollout", "contract_value": 18000000.0, "status": "completed"},
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["id"]

    res_add = client.post(
        f"/companies/{company_id}/resources",
        json={"resource_type": "human", "role_or_name": "Network Engineers", "count": 8},
    )
    assert res_add.status_code == 201
    resource_id = res_add.json()["id"]

    outcome_res = client.post(
        f"/companies/{company_id}/past-tenders",
        json={"tender_title": "District Wi-Fi Tender", "outcome": "won", "bid_amount": 15000000.0},
    )
    assert outcome_res.status_code == 201
    outcome_id = outcome_res.json()["id"]

    summary_res = client.get(f"/companies/{company_id}/twin-summary")
    assert summary_res.status_code == 200
    assert summary_res.json()["readiness_status"] == "ready"
    assert summary_res.json()["win_rate_pct"] == 100.0

    # Search listing
    search_res = client.get("/companies/?q=Starter")
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1
    assert search_res.json()["items"][0]["readiness_status"] == "ready"

    # Delete sub-resources cleanly
    assert client.delete(f"/companies/{company_id}/certifications/{cert_id}").status_code == 204
    assert client.delete(f"/companies/{company_id}/projects/{proj_id}").status_code == 204
    assert client.delete(f"/companies/{company_id}/resources/{resource_id}").status_code == 204
    assert client.delete(f"/companies/{company_id}/past-tenders/{outcome_id}").status_code == 204

    # Delete company and verify 404
    assert client.delete(f"/companies/{company_id}").status_code == 204
    assert client.get(f"/companies/{company_id}").status_code == 404


def test_company_validation_and_conflict_handling(client: TestClient) -> None:
    """Verify duplicate registration conflicts and performance count validation."""
    first = client.post(
        "/companies/",
        json={
            "name": "Alpha Systems",
            "registration_number": "REG-001",
            "past_tenders_participated": 5,
            "past_tenders_won": 2,
        },
    )
    assert first.status_code == 201
    company_id = first.json()["id"]

    duplicate = client.post(
        "/companies/",
        json={"name": "Alpha Duplicate", "registration_number": "REG-001"},
    )
    assert duplicate.status_code == 409

    invalid_create = client.post(
        "/companies/",
        json={
            "name": "Invalid Stats Corp",
            "past_tenders_participated": 1,
            "past_tenders_won": 3,
        },
    )
    assert invalid_create.status_code == 422

    invalid_patch = client.patch(
        f"/companies/{company_id}",
        json={"past_tenders_won": 10},
    )
    assert invalid_patch.status_code == 422
