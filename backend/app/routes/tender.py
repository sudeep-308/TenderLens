"""Tender ingestion, PDF processing, and requirement retrieval endpoints."""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from ..config import settings
from ..core.security import DELETE_ROLES, WRITE_ROLES, enforce_optional_roles, get_optional_current_user
from ..database.connection import get_db
from ..models.requirement import Requirement
from ..models.tender import Tender
from ..models.user import User
from ..services.pdf_extractor import PDFExtractionError, extract_pdf_content
from ..services.requirement_extractor import (
    VALID_CATEGORIES,
    extract_requirements_from_pages,
    summarize_requirements,
)

router = APIRouter(prefix="/tenders", tags=["Tenders"])

_ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
}


class RequirementOut(BaseModel):
    """Serialized requirement returned by tender endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tender_id: int
    category: str
    title: str
    description: str
    page_number: int | None
    mandatory: bool
    keywords_matched: list[str] | None
    confidence_score: float
    created_at: datetime


class RequirementSummaryOut(BaseModel):
    """Counts of extracted requirements by category."""

    total: int
    financial: int
    technical: int
    eligibility: int
    mandatory: int


class PageSummaryOut(BaseModel):
    """Per-page extraction statistics."""

    page_number: int
    char_count: int


class TenderOut(BaseModel):
    """Summary representation of an uploaded tender."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    reference_number: str | None
    issuing_organization: str | None
    filename: str
    file_size_bytes: int
    total_pages: int
    status: str
    created_at: datetime
    updated_at: datetime
    requirement_summary: RequirementSummaryOut


class TenderDetailOut(TenderOut):
    """Detailed tender response including extracted pages and requirements."""

    extracted_text: str | None
    pages_summary: list[PageSummaryOut]
    requirements: list[RequirementOut]


class TenderListOut(BaseModel):
    """Paginated list of tenders."""

    total: int
    items: list[TenderOut]


def _safe_remove_file(path: Path) -> None:
    """Remove a stored upload file if it exists without raising."""
    try:
        if path.exists() and path.is_file():
            path.unlink()
    except OSError:
        pass


def _build_tender_out(tender: Tender) -> TenderOut:
    """Build a TenderOut schema from a Tender ORM model."""
    summary = RequirementSummaryOut(**summarize_requirements(tender.requirements))
    return TenderOut(
        id=tender.id,
        title=tender.title,
        reference_number=tender.reference_number,
        issuing_organization=tender.issuing_organization,
        filename=tender.filename,
        file_size_bytes=tender.file_size_bytes,
        total_pages=tender.total_pages,
        status=tender.status,
        created_at=tender.created_at,
        updated_at=tender.updated_at,
        requirement_summary=summary,
    )


def _build_tender_detail(tender: Tender) -> TenderDetailOut:
    """Build a TenderDetailOut schema from a Tender ORM model."""
    pages_data = tender.pages_data or []
    pages_summary = [
        PageSummaryOut(
            page_number=page["page_number"],
            char_count=page.get("char_count", len(page.get("text", ""))),
        )
        for page in pages_data
    ]
    base = _build_tender_out(tender)
    return TenderDetailOut(
        **base.model_dump(),
        extracted_text=tender.extracted_text,
        pages_summary=pages_summary,
        requirements=[RequirementOut.model_validate(req) for req in tender.requirements],
    )


def _get_tender_or_404(tender_id: int, db: Session) -> Tender:
    """Fetch a Tender by ID or raise HTTP 404."""
    tender = db.query(Tender).filter(Tender.id == tender_id).first()
    if not tender:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tender with id {tender_id} was not found.",
        )
    return tender


@router.post(
    "/upload",
    response_model=TenderDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and process a tender PDF",
)
async def upload_tender(
    file: UploadFile = File(..., description="Tender document in PDF format"),
    title: str | None = Form(None, description="Optional tender title"),
    reference_number: str | None = Form(None, description="Optional RFP/tender reference number"),
    issuing_organization: str | None = Form(None, description="Optional issuing organization"),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> TenderDetailOut:
    """Ingest a PDF tender, extract page text, and persist classified requirements."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    original_name = Path(file.filename or "").name
    if not original_name or not original_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files (.pdf) are supported.",
        )

    if file.content_type and file.content_type.lower() not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{file.content_type}'. Expected application/pdf.",
        )

    content = await file.read()
    file_size = len(content)
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    stored_name = f"{uuid4().hex}_{original_name}"
    saved_path = settings.upload_path / stored_name
    saved_path.write_bytes(content)

    try:
        extraction = extract_pdf_content(saved_path)
    except PDFExtractionError as exc:
        _safe_remove_file(saved_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    extracted_requirements = extract_requirements_from_pages(extraction.pages)
    resolved_title = (
        (title or "").strip()
        or extraction.metadata.get("title")
        or Path(original_name).stem
    )

    tender = Tender(
        title=resolved_title[:255],
        reference_number=reference_number.strip() if reference_number else None,
        issuing_organization=issuing_organization.strip() if issuing_organization else None,
        filename=original_name,
        file_path=str(saved_path),
        file_size_bytes=file_size,
        total_pages=extraction.total_pages,
        extracted_text=extraction.full_text,
        pages_data=[page.to_dict() for page in extraction.pages],
        status="processed",
    )

    for req_data in extracted_requirements:
        tender.requirements.append(Requirement(**req_data))

    try:
        db.add(tender)
        db.commit()
        db.refresh(tender)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        _safe_remove_file(saved_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist tender in database: {exc}",
        ) from exc

    return _build_tender_detail(tender)


@router.get("/", response_model=TenderListOut, summary="List uploaded tenders")
def list_tenders(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    _current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> TenderListOut:
    """Return a paginated list of tenders ordered by most recently created."""
    total = db.query(Tender).count()
    tenders = (
        db.query(Tender)
        .order_by(Tender.created_at.desc(), Tender.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return TenderListOut(
        total=total,
        items=[_build_tender_out(item) for item in tenders],
    )


@router.get("/{tender_id}", response_model=TenderDetailOut, summary="Get tender details")
def get_tender(tender_id: int, db: Session = Depends(get_db)) -> TenderDetailOut:
    """Retrieve a single tender along with page stats and extracted requirements."""
    tender = _get_tender_or_404(tender_id, db)
    return _build_tender_detail(tender)


@router.get(
    "/{tender_id}/requirements",
    response_model=list[RequirementOut],
    summary="List requirements for a tender",
)
def get_tender_requirements(
    tender_id: int,
    category: str | None = Query(
        None,
        description="Filter by category: financial, technical, or eligibility",
    ),
    mandatory: bool | None = Query(None, description="Filter by mandatory flag"),
    db: Session = Depends(get_db),
) -> list[RequirementOut]:
    """Return requirements extracted for a tender, with optional category/mandatory filters."""
    _get_tender_or_404(tender_id, db)

    if category is not None and category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid category '{category}'. Expected one of: {', '.join(VALID_CATEGORIES)}.",
        )

    query = db.query(Requirement).filter(Requirement.tender_id == tender_id)
    if category is not None:
        query = query.filter(Requirement.category == category)
    if mandatory is not None:
        query = query.filter(Requirement.mandatory == mandatory)

    requirements = query.order_by(Requirement.id).all()
    return [RequirementOut.model_validate(req) for req in requirements]


@router.post(
    "/{tender_id}/reprocess",
    response_model=TenderDetailOut,
    summary="Reprocess an existing tender",
)
def reprocess_tender(
    tender_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> TenderDetailOut:
    """Re-run PDF text and requirement extraction for a stored tender."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    tender = _get_tender_or_404(tender_id, db)

    pdf_path = Path(tender.file_path)
    if pdf_path.exists() and pdf_path.is_file():
        try:
            extraction = extract_pdf_content(pdf_path)
        except PDFExtractionError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        tender.total_pages = extraction.total_pages
        tender.extracted_text = extraction.full_text
        tender.pages_data = [page.to_dict() for page in extraction.pages]
        pages_for_extraction = extraction.pages
    elif tender.pages_data:
        pages_for_extraction = tender.pages_data
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Neither the source PDF nor stored page text is available for reprocessing.",
        )

    extracted_requirements = extract_requirements_from_pages(pages_for_extraction)
    tender.requirements.clear()
    for req_data in extracted_requirements:
        tender.requirements.append(Requirement(**req_data))
    tender.status = "processed"

    db.commit()
    db.refresh(tender)
    return _build_tender_detail(tender)


@router.delete(
    "/{tender_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a tender",
)
def delete_tender(
    tender_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a tender, its extracted requirements, and its stored PDF file."""
    enforce_optional_roles(current_user, DELETE_ROLES)
    tender = _get_tender_or_404(tender_id, db)
    file_path = Path(tender.file_path)
    db.delete(tender)
    db.commit()
    _safe_remove_file(file_path)
