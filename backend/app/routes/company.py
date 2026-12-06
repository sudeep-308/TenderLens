"""Company Digital Twin CRUD, sub-resource, and readiness summary endpoints."""

from typing import TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.security import DELETE_ROLES, WRITE_ROLES, enforce_optional_roles, get_optional_current_user
from ..database.connection import get_db
from ..models.company import (
    Company,
    CompanyCertification,
    CompanyProject,
    CompanyResource,
    PastTenderOutcome,
)
from ..models.user import User
from ..schemas.company import (
    CertificationCreate,
    CertificationOut,
    CompanyCreate,
    CompanyDetailOut,
    CompanyListOut,
    CompanyOut,
    CompanyTwinSummaryOut,
    CompanyUpdate,
    PastTenderOutcomeCreate,
    PastTenderOutcomeOut,
    ProjectCreate,
    ProjectOut,
    ResourceCreate,
    ResourceOut,
)
from ..services.company_twin import build_company_twin_summary

router = APIRouter(prefix="/companies", tags=["Companies"])

ModelT = TypeVar("ModelT")


def _get_company_or_404(company_id: int, db: Session) -> Company:
    """Fetch a Company Digital Twin by ID or raise HTTP 404."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with id {company_id} was not found.",
        )
    return company


def _build_company_out(company: Company) -> CompanyOut:
    """Build a summary CompanyOut schema including computed readiness score."""
    summary = build_company_twin_summary(company)
    return CompanyOut(
        id=company.id,
        name=company.name,
        registration_number=company.registration_number,
        industry=company.industry,
        legal_structure=company.legal_structure,
        headquarters_location=company.headquarters_location,
        annual_turnover=company.annual_turnover,
        turnover_currency=company.turnover_currency,
        years_of_experience=company.years_of_experience,
        is_blacklisted=company.is_blacklisted,
        completeness_score=summary["completeness_score"],
        readiness_status=summary["readiness_status"],
        created_at=company.created_at,
        updated_at=company.updated_at,
    )


def _build_company_detail(company: Company) -> CompanyDetailOut:
    """Build a full CompanyDetailOut schema with nested records and summary."""
    summary = CompanyTwinSummaryOut(**build_company_twin_summary(company))
    return CompanyDetailOut(
        id=company.id,
        name=company.name,
        registration_number=company.registration_number,
        industry=company.industry,
        legal_structure=company.legal_structure,
        incorporation_year=company.incorporation_year,
        tax_id=company.tax_id,
        is_blacklisted=company.is_blacklisted,
        headquarters_location=company.headquarters_location,
        website=company.website,
        annual_turnover=company.annual_turnover,
        turnover_currency=company.turnover_currency,
        annual_turnover_history=company.annual_turnover_history,
        net_worth=company.net_worth,
        liquid_assets=company.liquid_assets,
        credit_limit=company.credit_limit,
        max_emd_capacity=company.max_emd_capacity,
        profitability_margin_pct=company.profitability_margin_pct,
        audited_financials_available=company.audited_financials_available,
        years_of_experience=company.years_of_experience,
        certifications=company.certifications or [],
        capabilities=company.capabilities,
        technical_domains=company.technical_domains or [],
        tech_stack=company.tech_stack or [],
        service_offerings=company.service_offerings or [],
        max_concurrent_projects=company.max_concurrent_projects,
        operating_regions=company.operating_regions or [],
        delivery_locations=company.delivery_locations or [],
        supports_onsite=company.supports_onsite,
        supports_remote=company.supports_remote,
        past_tenders_participated=company.past_tenders_participated,
        past_tenders_won=company.past_tenders_won,
        certification_records=[
            CertificationOut.model_validate(item) for item in company.certification_records
        ],
        projects=[ProjectOut.model_validate(item) for item in company.projects],
        resources=[ResourceOut.model_validate(item) for item in company.resources],
        past_tender_outcomes=[
            PastTenderOutcomeOut.model_validate(item) for item in company.past_tender_outcomes
        ],
        twin_summary=summary,
        created_at=company.created_at,
        updated_at=company.updated_at,
    )


def _create_child_record(
    company_id: int,
    model_cls: type[ModelT],
    payload_dict: dict,
    db: Session,
) -> ModelT:
    """Persist a child record attached to an existing company."""
    _get_company_or_404(company_id, db)
    record = model_cls(company_id=company_id, **payload_dict)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def _delete_child_record(
    company_id: int,
    record_id: int,
    model_cls: type[ModelT],
    resource_label: str,
    db: Session,
) -> None:
    """Delete a child record belonging to a company or raise HTTP 404."""
    _get_company_or_404(company_id, db)
    record = (
        db.query(model_cls)
        .filter(model_cls.id == record_id, model_cls.company_id == company_id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{resource_label} with id {record_id} for company {company_id} was not found.",
        )
    db.delete(record)
    db.commit()


@router.post(
    "/",
    response_model=CompanyDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a Company Digital Twin",
)
def create_company(
    payload: CompanyCreate,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> CompanyDetailOut:
    """Create a complete Company Digital Twin profile with optional nested records."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    scalar_data = payload.model_dump(
        exclude={
            "certification_records",
            "projects",
            "resources",
            "past_tender_outcomes",
        }
    )

    if scalar_data.get("registration_number") is not None:
        cleaned_reg = scalar_data["registration_number"].strip()
        scalar_data["registration_number"] = cleaned_reg or None

    company = Company(**scalar_data)
    for cert in payload.certification_records:
        company.certification_records.append(CompanyCertification(**cert.model_dump()))
    for project in payload.projects:
        company.projects.append(CompanyProject(**project.model_dump()))
    for resource in payload.resources:
        company.resources.append(CompanyResource(**resource.model_dump()))
    for outcome in payload.past_tender_outcomes:
        company.past_tender_outcomes.append(PastTenderOutcome(**outcome.model_dump()))

    try:
        db.add(company)
        db.commit()
        db.refresh(company)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A company with this registration number already exists.",
        ) from exc

    return _build_company_detail(company)


@router.get("/", response_model=CompanyListOut, summary="List Company Digital Twins")
def list_companies(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    q: str | None = Query(None, description="Optional search term matching name or industry"),
    db: Session = Depends(get_db),
) -> CompanyListOut:
    """Return a paginated list of Company Digital Twins."""
    query = db.query(Company)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Company.name.ilike(pattern),
                Company.industry.ilike(pattern),
            )
        )

    total = query.count()
    companies = (
        query.order_by(Company.created_at.desc(), Company.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return CompanyListOut(
        total=total,
        items=[_build_company_out(item) for item in companies],
    )


@router.get(
    "/{company_id}",
    response_model=CompanyDetailOut,
    summary="Get Company Digital Twin details",
)
def get_company(company_id: int, db: Session = Depends(get_db)) -> CompanyDetailOut:
    """Retrieve the full Company Digital Twin profile and readiness metrics."""
    company = _get_company_or_404(company_id, db)
    return _build_company_detail(company)


@router.patch(
    "/{company_id}",
    response_model=CompanyDetailOut,
    summary="Update a Company Digital Twin",
)
def update_company(
    company_id: int,
    payload: CompanyUpdate,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> CompanyDetailOut:
    """Partially update core attributes, financials, capabilities, or geography."""
    enforce_optional_roles(current_user, WRITE_ROLES)
    company = _get_company_or_404(company_id, db)
    updates = payload.model_dump(exclude_unset=True)

    if "registration_number" in updates and updates["registration_number"] is not None:
        cleaned_reg = updates["registration_number"].strip()
        updates["registration_number"] = cleaned_reg or None

    new_participated = updates.get("past_tenders_participated", company.past_tenders_participated)
    new_won = updates.get("past_tenders_won", company.past_tenders_won)
    if new_won > new_participated:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="past_tenders_won cannot exceed past_tenders_participated.",
        )

    for field, value in updates.items():
        setattr(company, field, value)

    try:
        db.commit()
        db.refresh(company)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A company with this registration number already exists.",
        ) from exc

    return _build_company_detail(company)


@router.delete(
    "/{company_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a Company Digital Twin",
)
def delete_company(
    company_id: int,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a company and all associated Digital Twin records."""
    enforce_optional_roles(current_user, DELETE_ROLES)
    company = _get_company_or_404(company_id, db)
    db.delete(company)
    db.commit()


@router.get(
    "/{company_id}/twin-summary",
    response_model=CompanyTwinSummaryOut,
    summary="Get Digital Twin readiness summary",
)
def get_company_twin_summary(
    company_id: int,
    db: Session = Depends(get_db),
) -> CompanyTwinSummaryOut:
    """Compute completeness scores and capability aggregates for a company."""
    company = _get_company_or_404(company_id, db)
    return CompanyTwinSummaryOut(**build_company_twin_summary(company))


@router.post(
    "/{company_id}/certifications",
    response_model=CertificationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a certification to a company",
)
def add_company_certification(
    company_id: int,
    payload: CertificationCreate,
    db: Session = Depends(get_db),
) -> CertificationOut:
    """Attach a structured certification record to a Company Digital Twin."""
    record = _create_child_record(company_id, CompanyCertification, payload.model_dump(), db)
    return CertificationOut.model_validate(record)


@router.delete(
    "/{company_id}/certifications/{cert_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a company certification",
)
def delete_company_certification(
    company_id: int,
    cert_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Remove a structured certification from a Company Digital Twin."""
    _delete_child_record(company_id, cert_id, CompanyCertification, "Certification", db)


@router.post(
    "/{company_id}/projects",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add project experience to a company",
)
def add_company_project(
    company_id: int,
    payload: ProjectCreate,
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Attach a previous or ongoing project record to a Company Digital Twin."""
    record = _create_child_record(company_id, CompanyProject, payload.model_dump(), db)
    return ProjectOut.model_validate(record)


@router.delete(
    "/{company_id}/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a company project",
)
def delete_company_project(
    company_id: int,
    project_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Remove a project record from a Company Digital Twin."""
    _delete_child_record(company_id, project_id, CompanyProject, "Project", db)


@router.post(
    "/{company_id}/resources",
    response_model=ResourceOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add an available resource to a company",
)
def add_company_resource(
    company_id: int,
    payload: ResourceCreate,
    db: Session = Depends(get_db),
) -> ResourceOut:
    """Attach a workforce, equipment, facility, or partner resource to a company."""
    record = _create_child_record(company_id, CompanyResource, payload.model_dump(), db)
    return ResourceOut.model_validate(record)


@router.delete(
    "/{company_id}/resources/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a company resource",
)
def delete_company_resource(
    company_id: int,
    resource_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Remove a resource record from a Company Digital Twin."""
    _delete_child_record(company_id, resource_id, CompanyResource, "Resource", db)


@router.post(
    "/{company_id}/past-tenders",
    response_model=PastTenderOutcomeOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record a past tender outcome",
)
def add_past_tender_outcome(
    company_id: int,
    payload: PastTenderOutcomeCreate,
    db: Session = Depends(get_db),
) -> PastTenderOutcomeOut:
    """Attach a historical tender outcome to a Company Digital Twin."""
    record = _create_child_record(company_id, PastTenderOutcome, payload.model_dump(), db)
    return PastTenderOutcomeOut.model_validate(record)


@router.delete(
    "/{company_id}/past-tenders/{outcome_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a past tender outcome",
)
def delete_past_tender_outcome(
    company_id: int,
    outcome_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Remove a past tender outcome from a Company Digital Twin."""
    _delete_child_record(company_id, outcome_id, PastTenderOutcome, "Past tender outcome", db)
