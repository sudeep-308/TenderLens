"""End-to-end tests for Phase 1 core infrastructure and document intelligence."""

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

    # 1: Catalog, 2: Pages, 3: Helvetica Font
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
    db_path = tmp_path / "test_tenderlens.db"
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


def test_home_health_and_swagger_endpoints(client: TestClient) -> None:
    """Verify home, health, and Swagger UI endpoints respond successfully."""
    home_res = client.get("/")
    assert home_res.status_code == 200
    assert home_res.json()["status"] == "running"

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert "database" in health_res.json()

    docs_res = client.get("/docs")
    assert docs_res.status_code == 200


def test_upload_rejects_non_pdf_file(client: TestClient) -> None:
    """Verify uploading a non-PDF file returns HTTP 400."""
    response = client.post(
        "/tenders/upload",
        files={"file": ("notes.txt", b"plain text content", "text/plain")},
    )
    assert response.status_code == 400
    assert "Only PDF files" in response.json()["detail"]


def test_end_to_end_tender_upload_extraction_and_crud(client: TestClient) -> None:
    """Upload a multi-page tender PDF and verify extraction, filtering, and deletion."""
    pdf_bytes = _build_test_pdf(
        [
            [
                "1. The bidder must have a minimum annual turnover of INR 10 crore in the last 3 years.",
                "2. Earnest Money Deposit (EMD) of INR 5 lakh shall be submitted as a bank guarantee.",
            ],
            [
                "3. The bidder must be a registered company with at least 5 years of experience in similar work.",
                "4. The proposed cloud software architecture must support REST API integration and 99.9% uptime SLA.",
            ],
        ]
    )

    upload_res = client.post(
        "/tenders/upload",
        data={
            "title": "Smart City Platform RFP",
            "reference_number": "RFP-2026-001",
            "issuing_organization": "Municipal Authority",
        },
        files={"file": ("sample_rfp.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_res.status_code == 201
    payload = upload_res.json()

    assert payload["title"] == "Smart City Platform RFP"
    assert payload["total_pages"] == 2
    assert payload["status"] == "processed"
    assert payload["requirement_summary"]["total"] >= 3
    assert payload["requirement_summary"]["financial"] >= 1
    assert payload["requirement_summary"]["eligibility"] >= 1
    assert payload["requirement_summary"]["technical"] >= 1

    tender_id = payload["id"]

    # List tenders
    list_res = client.get("/tenders/")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # Filter requirements by category
    fin_res = client.get(f"/tenders/{tender_id}/requirements?category=financial")
    assert fin_res.status_code == 200
    assert len(fin_res.json()) >= 1
    assert all(req["category"] == "financial" for req in fin_res.json())

    # Reprocess tender
    reprocess_res = client.post(f"/tenders/{tender_id}/reprocess")
    assert reprocess_res.status_code == 200
    assert reprocess_res.json()["status"] == "processed"

    # Delete tender and verify removal
    delete_res = client.delete(f"/tenders/{tender_id}")
    assert delete_res.status_code == 204

    get_after_delete = client.get(f"/tenders/{tender_id}")
    assert get_after_delete.status_code == 404
