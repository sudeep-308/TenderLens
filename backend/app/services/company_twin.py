"""Company Digital Twin analytics, completeness scoring, and snapshot builder."""

from typing import Any

from ..models.company import Company


def _score_ratio(completed_checks: int, total_checks: int) -> float:
    """Compute a rounded 0-100 score from satisfied checks."""
    if total_checks <= 0:
        return 0.0
    return round((completed_checks / total_checks) * 100.0, 1)


def _collect_all_certifications(company: Company) -> tuple[list[str], int]:
    """Merge legacy JSON certification strings and structured active certifications."""
    seen_lower: set[str] = set()
    merged: list[str] = []

    for cert_name in company.certifications or []:
        cleaned = str(cert_name).strip()
        if cleaned and cleaned.lower() not in seen_lower:
            seen_lower.add(cleaned.lower())
            merged.append(cleaned)

    active_structured = 0
    for record in company.certification_records or []:
        if record.is_active:
            active_structured += 1
            cleaned = record.name.strip()
            if cleaned and cleaned.lower() not in seen_lower:
                seen_lower.add(cleaned.lower())
                merged.append(cleaned)

    active_count = max(len(merged), active_structured)
    return merged, active_count


def build_company_twin_summary(company: Company) -> dict[str, Any]:
    """Evaluate Digital Twin completeness and compute key operational aggregates."""
    financial_checks = sum(
        [
            company.annual_turnover is not None,
            company.net_worth is not None,
            (company.credit_limit is not None or company.max_emd_capacity is not None),
            bool(company.audited_financials_available),
        ]
    )
    technical_checks = sum(
        [
            bool(company.capabilities and company.capabilities.strip()),
            bool(company.technical_domains),
            bool(company.tech_stack or company.service_offerings),
        ]
    )
    experience_checks = sum(
        [
            company.years_of_experience is not None,
            bool(company.projects),
        ]
    )

    all_certifications, active_certs_count = _collect_all_certifications(company)
    certification_score = 100.0 if active_certs_count > 0 else 0.0

    resources = company.resources or []
    resource_score = 100.0 if resources else 0.0

    geo_checks = sum(
        [
            bool(company.headquarters_location),
            bool(company.operating_regions or company.delivery_locations),
        ]
    )

    outcomes = company.past_tender_outcomes or []
    if outcomes:
        total_past_tenders = max(len(outcomes), company.past_tenders_participated or 0)
        won_from_records = sum(1 for item in outcomes if item.outcome == "won")
        won_past_tenders = max(won_from_records, company.past_tenders_won or 0)
    else:
        total_past_tenders = company.past_tenders_participated or 0
        won_past_tenders = company.past_tenders_won or 0

    won_past_tenders = min(won_past_tenders, total_past_tenders) if total_past_tenders else 0
    win_rate_pct = (
        round((won_past_tenders / total_past_tenders) * 100.0, 1)
        if total_past_tenders > 0
        else None
    )
    past_perf_score = 100.0 if total_past_tenders > 0 else 0.0

    dimension_scores = {
        "financial_capacity": _score_ratio(financial_checks, 4),
        "technical_capabilities": _score_ratio(technical_checks, 3),
        "project_experience": _score_ratio(experience_checks, 2),
        "certifications": certification_score,
        "available_resources": resource_score,
        "geographical_capabilities": _score_ratio(geo_checks, 2),
        "past_performance": past_perf_score,
    }

    completeness_score = round(
        sum(dimension_scores.values()) / len(dimension_scores),
        1,
    )

    if completeness_score >= 80.0:
        readiness_status = "ready"
    elif completeness_score >= 45.0:
        readiness_status = "partial"
    else:
        readiness_status = "incomplete"

    missing_sections = [
        dimension for dimension, score in dimension_scores.items() if score < 50.0
    ]

    projects = company.projects or []
    completed_projects = [proj for proj in projects if proj.status == "completed"]
    completed_values = [
        float(proj.contract_value)
        for proj in completed_projects
        if proj.contract_value is not None
    ]
    total_completed_value = round(sum(completed_values), 2)
    max_single_value = round(max(completed_values), 2) if completed_values else 0.0
    total_resource_headcount = sum(int(res.count or 0) for res in resources)

    return {
        "completeness_score": completeness_score,
        "readiness_status": readiness_status,
        "dimension_scores": dimension_scores,
        "missing_sections": missing_sections,
        "all_certifications": all_certifications,
        "active_certifications_count": active_certs_count,
        "total_projects_count": len(projects),
        "completed_projects_count": len(completed_projects),
        "total_completed_contract_value": total_completed_value,
        "max_single_project_value": max_single_value,
        "total_resource_headcount": total_resource_headcount,
        "total_past_tenders": total_past_tenders,
        "won_past_tenders": won_past_tenders,
        "win_rate_pct": win_rate_pct,
    }
