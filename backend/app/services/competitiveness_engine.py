"""Bid Competitiveness & Pricing Intelligence Engine."""

from datetime import datetime, timezone
import re
from typing import Any

from ..models.company import Company
from ..models.tender import Tender
from .company_twin import build_company_twin_summary
from .eligibility_engine import (
    _extract_monetary_amount,
    _resolve_company_experience_years,
    _resolve_company_turnover,
    assess_company_eligibility,
)

DIMENSION_WEIGHTS: dict[str, float] = {
    "technical_capability": 0.25,
    "relevant_experience": 0.20,
    "financial_capacity": 0.20,
    "resource_availability": 0.15,
    "certification_alignment": 0.10,
    "past_performance": 0.10,
}


def _extract_profile_tokens(company: Company) -> set[str]:
    """Collect normalized technical and domain tokens from the Company Digital Twin."""
    raw_items: list[str] = []
    if company.capabilities:
        raw_items.append(company.capabilities)
    if company.industry:
        raw_items.append(company.industry)
    raw_items.extend(company.technical_domains or [])
    raw_items.extend(company.tech_stack or [])
    raw_items.extend(company.service_offerings or [])
    for res in company.resources or []:
        raw_items.extend(res.skill_tags or [])
    for proj in company.projects or []:
        raw_items.extend(proj.technologies_used or [])
        if proj.domain:
            raw_items.append(proj.domain)

    tokens = set(re.findall(r"[a-z0-9]{3,}", " ".join(str(x) for x in raw_items).lower()))
    return tokens


def _estimate_tender_value(tender: Tender, company: Company) -> tuple[float | None, str]:
    """Infer approximate tender contract value from non-EMD monetary amounts."""
    candidate_values: list[tuple[float, str]] = []
    for req in tender.requirements or []:
        text = req.description or ""
        lower = text.lower()
        if any(kw in lower for kw in ("emd", "earnest money", "bid security", "turnover", "net worth")):
            continue
        parsed = _extract_monetary_amount(text)
        if parsed:
            candidate_values.append((parsed[0], parsed[1]))

    if candidate_values:
        val, curr = max(candidate_values, key=lambda item: item[0])
        return round(val, 2), curr

    # Fallback: estimate from tender turnover mention (typically ~1.2x contract value) or company project scale
    for req in tender.requirements or []:
        text = req.description or ""
        if "turnover" in text.lower():
            parsed = _extract_monetary_amount(text)
            if parsed:
                return round(parsed[0] * 0.8, 2), parsed[1]

    completed_vals = [
        float(p.contract_value)
        for p in (company.projects or [])
        if p.contract_value is not None
    ]
    if completed_vals:
        return round(sum(completed_vals) / len(completed_vals), 2), company.turnover_currency

    return None, company.turnover_currency


def analyze_competitiveness(
    company: Company,
    tender: Tender,
    eligibility_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute weighted multi-dimensional competitiveness and pricing intelligence."""
    twin_summary = build_company_twin_summary(company)
    eligibility = eligibility_report or assess_company_eligibility(company=company, tender=tender)

    # 1. Technical capability (0-100)
    tech_reqs = [a for a in eligibility["requirement_assessments"] if a["category"] == "technical"]
    if tech_reqs:
        tech_pass = sum(1.0 if a["status"] == "PASS" else 0.45 if a["status"] == "REVIEW" else 0.0 for a in tech_reqs)
        tech_score = round((tech_pass / len(tech_reqs)) * 100.0, 1)
    else:
        profile_tokens = _extract_profile_tokens(company)
        tender_tokens = set(re.findall(r"[a-z0-9]{4,}", (tender.extracted_text or "").lower()))
        overlap = len(profile_tokens & tender_tokens)
        tech_score = round(min(100.0, 35.0 + overlap * 5.0), 1) if profile_tokens else 35.0

    # 2. Relevant experience (0-100)
    years_exp, _ = _resolve_company_experience_years(company)
    completed_count = twin_summary["completed_projects_count"]
    years_pts = min(50.0, (years_exp or 0.0) * 5.0)
    proj_pts = min(50.0, completed_count * 15.0 + (10.0 if any(p.completion_certificate_available for p in (company.projects or [])) else 0.0))
    experience_score = round(min(100.0, years_pts + proj_pts), 1)

    # 3. Financial capacity (0-100)
    turnover, _ = _resolve_company_turnover(company)
    fin_reqs = [a for a in eligibility["requirement_assessments"] if a["category"] == "financial"]
    if fin_reqs:
        fin_pass = sum(1.0 if a["status"] == "PASS" else 0.45 if a["status"] == "REVIEW" else 0.0 for a in fin_reqs)
        fin_ratio_score = (fin_pass / len(fin_reqs)) * 70.0
    else:
        fin_ratio_score = 45.0 if turnover else 20.0
    fin_depth_bonus = (
        (10.0 if company.net_worth and company.net_worth > 0 else 0.0)
        + (10.0 if company.audited_financials_available else 0.0)
        + (10.0 if (company.max_emd_capacity or company.credit_limit or company.liquid_assets) else 0.0)
    )
    financial_score = round(min(100.0, fin_ratio_score + fin_depth_bonus), 1)

    # 4. Resource availability (0-100)
    headcount = twin_summary["total_resource_headcount"]
    resources = company.resources or []
    if headcount > 0:
        avg_avail = sum((r.availability_pct or 0.0) * (r.count or 1) for r in resources) / headcount
        headcount_pts = min(55.0, headcount * 2.5)
        avail_pts = (avg_avail / 100.0) * 45.0
        resource_score = round(min(100.0, headcount_pts + avail_pts), 1)
    else:
        resource_score = 30.0 if company.max_concurrent_projects else 20.0

    # 5. Certification alignment (0-100)
    cert_reqs = [a for a in eligibility["requirement_assessments"] if "certification" in a["rule_matched"]]
    if cert_reqs:
        cert_pass = sum(1.0 if a["status"] == "PASS" else 0.4 if a["status"] == "REVIEW" else 0.0 for a in cert_reqs)
        cert_score = round((cert_pass / len(cert_reqs)) * 100.0, 1)
    else:
        active_certs = twin_summary["active_certifications_count"]
        cert_score = round(min(100.0, 30.0 + active_certs * 25.0), 1) if active_certs else 30.0

    # 6. Past performance & win rate (0-100)
    win_rate = twin_summary["win_rate_pct"]
    total_past = twin_summary["total_past_tenders"]
    if win_rate is not None and total_past > 0:
        sample_confidence = min(1.0, total_past / 5.0)
        past_score = round((win_rate * sample_confidence) + (50.0 * (1.0 - sample_confidence)), 1)
    else:
        past_score = 45.0

    dimension_scores = {
        "technical_capability": tech_score,
        "relevant_experience": experience_score,
        "financial_capacity": financial_score,
        "resource_availability": resource_score,
        "certification_alignment": cert_score,
        "past_performance": past_score,
    }

    overall_score = round(
        sum(dimension_scores[dim] * weight for dim, weight in DIMENSION_WEIGHTS.items()),
        1,
    )

    if company.is_blacklisted:
        overall_score = 0.0

    # Strengths & gaps
    dimension_labels = {
        "technical_capability": "Technical & Domain Alignment",
        "relevant_experience": "Relevant Project Track Record",
        "financial_capacity": "Financial & Bonding Capacity",
        "resource_availability": "Delivery Resource Availability",
        "certification_alignment": "Compliance & ISO Certifications",
        "past_performance": "Historical Tender Win Performance",
    }
    strengths: list[str] = []
    gaps: list[str] = []
    for dim, sc in dimension_scores.items():
        label = dimension_labels[dim]
        if sc >= 72.0:
            strengths.append(f"{label} ({sc}/100)")
        elif sc < 55.0:
            gaps.append(f"{label} needs strengthening ({sc}/100)")

    # Pricing & margin intelligence
    estimated_value, est_currency = _estimate_tender_value(tender, company)
    base_margin = company.profitability_margin_pct if company.profitability_margin_pct is not None else 12.0
    if overall_score >= 75.0:
        recommended_margin = round(min(24.0, max(8.0, base_margin + 2.0)), 1)
        pricing_posture = "Value-Led Premium"
    elif overall_score >= 55.0:
        recommended_margin = round(min(18.0, max(6.0, base_margin)), 1)
        pricing_posture = "Balanced Competitive"
    else:
        recommended_margin = round(min(14.0, max(4.0, base_margin - 2.0)), 1)
        pricing_posture = "Aggressive Cost-Optimized"

    if overall_score >= 75.0:
        tier = "Strong Contender"
    elif overall_score >= 55.0:
        tier = "Competitive"
    elif overall_score >= 35.0:
        tier = "Moderate / Conditional"
    else:
        tier = "Weak Position"

    # Calibrated win probability
    if company.is_blacklisted or eligibility["eligibility_status"] == "FAIL":
        win_prob = 5.0
    else:
        prior = win_rate if win_rate is not None else 45.0
        blended = (0.7 * overall_score) + (0.3 * prior)
        if eligibility["eligibility_status"] == "REVIEW":
            blended *= 0.85
        win_prob = round(min(92.0, max(8.0, blended)), 1)

    dimension_breakdown = [
        {
            "dimension": dim,
            "label": dimension_labels[dim],
            "weight": DIMENSION_WEIGHTS[dim],
            "score": dimension_scores[dim],
            "weighted_contribution": round(dimension_scores[dim] * DIMENSION_WEIGHTS[dim], 1),
        }
        for dim in DIMENSION_WEIGHTS
    ]

    return {
        "tender_id": tender.id,
        "tender_title": tender.title,
        "company_id": company.id,
        "company_name": company.name,
        "competitiveness_score": overall_score,
        "competitive_tier": tier,
        "win_probability_pct": win_prob,
        "dimension_breakdown": dimension_breakdown,
        "strengths": strengths,
        "gaps": gaps,
        "pricing_intelligence": {
            "estimated_contract_value": estimated_value,
            "currency": est_currency,
            "recommended_margin_pct": recommended_margin,
            "pricing_posture": pricing_posture,
            "historical_win_rate_pct": win_rate,
            "historical_sample_size": total_past,
        },
        "evaluated_at": datetime.now(timezone.utc),
    }
