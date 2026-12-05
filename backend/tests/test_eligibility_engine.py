"""Tests for Phase 2 Step 2: Eligibility Assessment Engine."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.config import settings
from backend.app.database.connection import Base, get_db
from backend.app.main import app


def _escape_pdf_text(text: str) -> str:
    """Escape characters that have special meaning inside PDF string literals."""
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_test_pdf(pages_lines: list[list[str]]) -> bytes:
    """Generate a minimal valid multi-page PDF document containing text lines."""
    objects: list[bytes] = []
    page_obj_nums = [5 + 2 * i for i in range(len(pages_lines))]
    kids_str = " ".join(f"{num} 0 R" for num in page_obj_nums)

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{kids_str}] /Count {len(pages_lines)} >>".encode("latin-1"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for index, lines in enumerate(pages_lines):
        content_obj_num = 4 + 2 * index
        text_ops = ["BT", "/F1 11 Tf", "72 740 Td"]
        for line in lines:
            text_ops.append(f"({_escape_pdf_text(line)}) Tj")
            text_ops.append("0 -18 Td")
        text_ops.append("ET")
        stream_data = "\n".join(text_ops).encode("latin-1")

        content_obj = (
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
            + stream_data
            + b"\nendstream"
        )
        page_obj = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_obj_num} 0 R >>"
        ).encode("latin-1")

        objects.append(content_obj)
        objects.append(page_obj)

    buffer = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]

    for obj_num, obj_body in enumerate(objects, start=1):
        offsets.append(len(buffer))
        buffer.extend(f"{obj_num} 0 obj\n".encode("latin-1"))
        buffer.extend(obj_body)
        buffer.extend(b"\nendobj\n")

    xref_offset = len(buffer)
    buffer.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buffer.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        buffer.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))

    buffer.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(buffer)


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by an isolated SQLite DB and upload dir."""
    db_path = tmp_path / "test_eligibility.db"
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(upload_dir))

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


def _upload_sample_tender(client: TestClient) -> int:
    """Upload a standard RFP PDF and return its created tender_id."""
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
    res = client.post(
        "/tenders/upload",
        data={"title": "Digital Citizen Portal RFP"},
        files={"file": ("portal_rfp.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_eligibility_pass_for_qualified_company(client: TestClient) -> None:
    """Verify a qualified Company Digital Twin receives PASS with full evidence."""
    tender_id = _upload_sample_tender(client)

    company_res = client.post(
        "/companies/",
        json={
            "name": "Qualified Cloud Systems Pvt Ltd",
            "registration_number": "CIN-QUAL-001",
            "legal_structure": "Private Limited",
            "is_blacklisted": False,
            "annual_turnover": 250000000.0,
            "turnover_currency": "INR",
            "max_emd_capacity": 2000000.0,
            "years_of_experience": 8,
            "capabilities": "Enterprise cloud software architecture, REST API integration, and security.",
            "technical_domains": ["Cloud Infrastructure", "Cybersecurity", "REST APIs"],
            "certifications": ["ISO 27001:2022"],
            "projects": [
                {
                    "title": "State E-Gov Portal",
                    "contract_value": 30000000.0,
                    "currency": "INR",
                    "status": "completed",
                    "completion_certificate_available": True,
                }
            ],
        },
    )
    assert company_res.status_code == 201
    company_id = company_res.json()["id"]

    eval_res = client.post(
        "/analysis/eligibility",
        json={"tender_id": tender_id, "company_id": company_id},
    )
    assert eval_res.status_code == 200
    report = eval_res.json()

    assert report["eligibility_status"] == "PASS"
    assert report["eligibility_score"] == 100.0
    assert report["blocking_issues"] == []
    assert report["missing_evidence"] == []
    assert report["summary"]["mandatory_failed"] == 0
    assert report["summary"]["mandatory_review"] == 0
    assert report["summary"]["passed_count"] == report["summary"]["total_requirements"]
    assert all(item["company_evidence"] for item in report["requirement_assessments"])

    # Verify GET shortcut returns identical status
    get_res = client.get(f"/analysis/tenders/{tender_id}/eligibility?company_id={company_id}")
    assert get_res.status_code == 200
    assert get_res.json()["eligibility_status"] == "PASS"


def test_eligibility_fail_for_thresholds_certifications_and_blacklist(client: TestClient) -> None:
    """Verify mandatory shortfalls and blacklisting produce FAIL with blocking issues."""
    tender_id = _upload_sample_tender(client)

    company_res = client.post(
        "/companies/",
        json={
            "name": "Underqualified Vendor Ltd",
            "registration_number": "CIN-FAIL-001",
            "annual_turnover": 40000000.0,
            "turnover_currency": "INR",
            "max_emd_capacity": 100000.0,
            "years_of_experience": 2,
            "certifications": ["ISO 9001"],
            "capabilities": "Basic web hosting",
            "projects": [],
        },
    )
    assert company_res.status_code == 201
    company_id = company_res.json()["id"]

    fail_res = client.post(
        "/analysis/eligibility",
        json={"tender_id": tender_id, "company_id": company_id},
    )
    assert fail_res.status_code == 200
    report = fail_res.json()

    assert report["eligibility_status"] == "FAIL"
    assert report["summary"]["mandatory_failed"] >= 3
    assert len(report["blocking_issues"]) >= 3

    # Blacklisted company should always FAIL with score 0.0
    patch_res = client.patch(f"/companies/{company_id}", json={"is_blacklisted": True})
    assert patch_res.status_code == 200

    blacklisted_res = client.post(
        "/analysis/eligibility",
        json={"tender_id": tender_id, "company_id": company_id},
    )
    assert blacklisted_res.status_code == 200
    assert blacklisted_res.json()["eligibility_status"] == "FAIL"
    assert blacklisted_res.json()["eligibility_score"] == 0.0
    assert any("blacklisted" in issue.lower() for issue in blacklisted_res.json()["blocking_issues"])


def test_eligibility_review_identifies_missing_evidence(client: TestClient) -> None:
    """Verify incomplete Company Digital Twin and qualitative clauses trigger REVIEW."""
    pdf_bytes = _build_test_pdf(
        [
            [
                "1. The bidder must have a minimum annual turnover of INR 5 crore in the last 3 years.",
                "2. The bidder must submit valid GST and PAN tax registration details.",
                "3. The bidder must submit a signed Power of Attorney with the bid.",
            ]
        ]
    )
    upload_res = client.post(
        "/tenders/upload",
        data={"title": "Compliance Review Tender"},
        files={"file": ("review_rfp.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_res.status_code == 201
    tender_id = upload_res.json()["id"]

    company_res = client.post(
        "/companies/",
        json={"name": "Incomplete Profile Co"},
    )
    assert company_res.status_code == 201
    company_id = company_res.json()["id"]

    review_res = client.post(
        "/analysis/eligibility",
        json={"tender_id": tender_id, "company_id": company_id},
    )
    assert review_res.status_code == 200
    report = review_res.json()

    assert report["eligibility_status"] == "REVIEW"
    assert report["summary"]["mandatory_failed"] == 0
    assert report["summary"]["mandatory_review"] >= 2
    assert any("annual_turnover" in item for item in report["missing_evidence"])
    assert any("tax_id" in item for item in report["missing_evidence"])


def test_eligibility_missing_resources_return_404(client: TestClient) -> None:
    """Verify non-existent tender or company IDs return HTTP 404."""
    res = client.post(
        "/analysis/eligibility",
        json={"tender_id": 9999, "company_id": 9999},
    )
    assert res.status_code == 404
