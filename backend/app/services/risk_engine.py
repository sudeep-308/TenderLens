"""Risk Analysis Engine evaluating financial, contractual, technical, operational, compliance, and delivery risks."""

from datetime import datetime, timezone
import re
from typing import Any

from ..models.company import Company
from ..models.tender import Tender
from .company_twin import build_company_twin_summary
from .eligibility_engine import (
    _extract_monetary_amount,
    _format_money,
    _resolve_company_turnover,
    assess_company_eligibility,
)

RISK_CATEGORIES: tuple[str, ...] = (
    "financial",
    "contractual",
    "technical",
    "operational",
    "compliance",
    "delivery",
)

_LIKELIHOOD_SCORES = {"low": 1, "medium": 2, "high": 3}
_IMPACT_SCORES = {"low": 1, "medium": 2, "high": 3, "critical": 4}

_CONTRACTUAL_CLAUSES: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "Liquidated Damages / Penalty Exposure",
        r"\b(?:liquidated\s+damages|penalty|penalties|sla\s+deduction|forfeiture)\b",
        "medium",
        "high",
        "Negotiate penalty caps (e.g., max 5-10% of contract value) and build schedule buffers.",
    ),
    (
        "Unlimited Liability / Broad Indemnity",
        r"\b(?:unlimited\s+liability|indemnif(?:y|ication)|hold\s+harmless)\b",
        "medium",
        "critical",
        "Request a mutual liability cap tied to fees paid and clarify third-party IP indemnity scope.",
    ),
    (
        "Termination for Convenience / Unilateral Exit",
        r"\b(?:termination\s+for\s+convenience|terminate\s+without\s+cause|unilateral\s+termination)\b",
        "low",
        "high",
        "Ensure wind-down cost recovery and milestone-based payment protection in contract clarifications.",
    ),
    (
        "IP Assignment & Source Code Escrow",
        r"\b(?:intellectual\s+property|ip\s+transfer|source\s+code\s+escrow|exclusive\s+ownership)\b",
        "medium",
        "medium",
        "Carve out pre-existing company frameworks/accelerators as background IP.",
    ),
    (
        "Delayed Payment Terms / Retention Money",
        r"\b(?:retention\s+money|payment\s+within\s+(?:60|90|120)\s+days|milestone\s+holdback)\b",
        "high",
        "medium",
        "Verify working capital credit line covers extended receivable cycles and retention holdbacks.",
    ),
)

_OPERATIONAL_CLAUSES: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "Aggressive Delivery / Mobilization Timeline",
        r"\b(?:within\s+(?:15|30|45)\s+days|immediate\s+deployment|strict\s+timeline|fast[-\s]?track)\b",
        "high",
        "high",
        "Pre-allocate core delivery team and prepare reusable deployment blueprints prior to award.",
    ),
    (
        "24x7 Support / High-Availability SLA Mandate",
        r"\b(?:24\s*[x×]\s*7|99\.9[59]?\s*%|zero\s+downtime|disaster\s+recovery)\b",
        "medium",
        "high",
        "Staff multi-shift SRE/support rotation and verify automated failover architecture costs.",
    ),
)


def _severity_from_score(score_100: float) -> str:
    """Map a 0-100 risk score to low/medium/high/critical severity."""
    if score_100 >= 75.0:
        return "critical"
    if score_100 >= 50.0:
        return "high"
    if score_100 >= 25.0:
        return "medium"
    return "low"


def _make_risk(
    *,
    category: str,
    title: str,
    description: str,
    likelihood: str,
    impact: str,
    mitigation: str,
    evidence_reference: str,
    page_number: int | None = None,
) -> dict[str, Any]:
    """Construct a normalized risk item with Likelihood x Impact score (0-100)."""
    l_val = _LIKELIHOOD_SCORES[likelihood]
    i_val = _IMPACT_SCORES[impact]
    raw_score = round((l_val * i_val / 12.0) * 100.0, 1)
    return {
        "category": category,
        "title": title,
        "description": description,
        "likelihood": likelihood,
        "impact": impact,
        "severity": _severity_from_score(raw_score),
        "risk_score": raw_score,
        "mitigation": mitigation,
        "evidence_reference": evidence_reference,
        "page_number": page_number,
    }


def _find_clause_evidence(tender: Tender, pattern: str) -> tuple[int | None, str] | None:
    """Search page-level tender text for a regex pattern and return page number + snippet."""
    regex = re.compile(pattern, re.IGNORECASE)
    for page in tender.pages_data or []:
        text = page.get("text", "") or ""
        match = regex.search(text)
        if match:
            start = max(0, match.start() - 45)
            end = min(len(text), match.end() + 75)
            snippet = " ".join(text[start:end].split())
            return page.get("page_number"), snippet

    full_text = tender.extracted_text or ""
    match = regex.search(full_text)
    if match:
        start = max(0, match.start() - 45)
        end = min(len(full_text), match.end() + 75)
        return None, " ".join(full_text[start:end].split())
    return None


def analyze_tender_risks(
    company: Company,
    tender: Tender,
    eligibility_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Identify and score tender risks across six enterprise risk categories."""
    twin_summary = build_company_twin_summary(company)
    eligibility = eligibility_report or assess_company_eligibility(company=company, tender=tender)
    risks: list[dict[str, Any]] = []

    # 1. Compliance & Eligibility Risks
    if company.is_blacklisted:
        risks.append(
            _make_risk(
                category="compliance",
                title="Active Blacklisting / Debarment Disqualification",
                description="Company Digital Twin is flagged as blacklisted/debarred, creating immediate bid rejection exposure.",
                likelihood="high",
                impact="critical",
                mitigation="Do not bid until formal debarment clearance or legal exoneration is documented.",
                evidence_reference="company.is_blacklisted = True",
            )
        )

    mandatory_failed = eligibility["summary"]["mandatory_failed"]
    mandatory_review = eligibility["summary"]["mandatory_review"]
    if mandatory_failed > 0:
        risks.append(
            _make_risk(
                category="compliance",
                title="Mandatory Eligibility Shortfalls",
                description=f"{mandatory_failed} mandatory tender requirement(s) failed automated verification against the Company Digital Twin.",
                likelihood="high",
                impact="critical",
                mitigation="Evaluate consortium/joint-venture bidding if permitted, or withdraw (No-Bid).",
                evidence_reference="; ".join(eligibility["blocking_issues"][:2]) or "Eligibility report FAIL",
            )
        )
    elif mandatory_review > 0:
        risks.append(
            _make_risk(
                category="compliance",
                title="Unverified Mandatory Compliance Evidence",
                description=f"{mandatory_review} mandatory requirement(s) lack verified supporting data and require manual confirmation.",
                likelihood="medium",
                impact="high",
                mitigation="Complete missing Digital Twin records and attach notarized certificates before submission.",
                evidence_reference="; ".join(eligibility["missing_evidence"][:3]) or "Eligibility REVIEW items",
            )
        )

    if not company.audited_financials_available:
        risks.append(
            _make_risk(
                category="compliance",
                title="Audited Financials Flagged Unavailable",
                description="Audited financial statements are not confirmed available in the Company Digital Twin.",
                likelihood="medium",
                impact="medium",
                mitigation="Upload CA-certified balance sheets and P&L statements for the last 3 fiscal years.",
                evidence_reference="company.audited_financials_available = False",
            )
        )

    # 2. Financial Risks (EMD/Turnover stretch + Margin health)
    turnover, turnover_src = _resolve_company_turnover(company)
    for req in tender.requirements or []:
        parsed = _extract_monetary_amount(req.description or "")
        if not parsed:
            continue
        amount, currency, raw_label = parsed
        desc_lower = (req.description or "").lower()
        if any(k in desc_lower for k in ("turnover", "revenue")) and turnover is not None:
            if currency == company.turnover_currency.upper():
                ratio = turnover / amount if amount > 0 else 10.0
                if ratio < 1.0:
                    risks.append(
                        _make_risk(
                            category="financial",
                            title="Annual Turnover Threshold Deficit",
                            description=f"Required turnover ({_format_money(amount, currency)}) exceeds {turnover_src} ({_format_money(turnover, currency)}).",
                            likelihood="high",
                            impact="critical",
                            mitigation="Explore JV/consortium partner turnover pooling if tender permits.",
                            evidence_reference=f"Page {req.page_number or '?'}: {raw_label} vs {turnover_src}",
                            page_number=req.page_number,
                        )
                    )
                elif ratio < 1.35:
                    risks.append(
                        _make_risk(
                            category="financial",
                            title="Tight Annual Turnover Headroom",
                            description=f"Company turnover provides less than 35% margin above the required {_format_money(amount, currency)}.",
                            likelihood="medium",
                            impact="medium",
                            mitigation="Verify multi-year turnover averaging rules and include audited FY statements.",
                            evidence_reference=f"Page {req.page_number or '?'}: {raw_label}",
                            page_number=req.page_number,
                        )
                    )
        if any(k in desc_lower for k in ("emd", "earnest money", "bid security", "bank guarantee")):
            emd_cap = company.max_emd_capacity or company.liquid_assets
            if emd_cap is None:
                risks.append(
                    _make_risk(
                        category="financial",
                        title="Unverified EMD / Bid Security Liquidity",
                        description=f"Tender specifies security/EMD ({raw_label}), but EMD capacity and liquid assets are unset.",
                        likelihood="medium",
                        impact="high",
                        mitigation="Confirm bank guarantee limit and liquid cash reserves prior to bid pricing.",
                        evidence_reference=f"Page {req.page_number or '?'}: {raw_label}",
                        page_number=req.page_number,
                    )
                )
            elif currency == company.turnover_currency.upper() and emd_cap < amount:
                risks.append(
                    _make_risk(
                        category="financial",
                        title="Insufficient EMD / Bank Guarantee Capacity",
                        description=f"Required security ({_format_money(amount, currency)}) exceeds company capacity ({_format_money(emd_cap, currency)}).",
                        likelihood="high",
                        impact="high",
                        mitigation="Arrange interim bank guarantee enhancement or MSME EMD exemption if eligible.",
                        evidence_reference=f"Page {req.page_number or '?'}: {raw_label}",
                        page_number=req.page_number,
                    )
                )

    if company.profitability_margin_pct is not None and company.profitability_margin_pct < 6.0:
        risks.append(
            _make_risk(
                category="financial",
                title="Thin Historical Operating Margin",
                description=f"Company profitability margin ({company.profitability_margin_pct:.1f}%) leaves limited buffer for bid price compression.",
                likelihood="medium",
                impact="high",
                mitigation="Enforce minimum gross-margin floor in pricing review and avoid aggressive discounting.",
                evidence_reference=f"company.profitability_margin_pct = {company.profitability_margin_pct:.1f}%",
            )
        )

    # 3. Contractual Risks (clause scanning)
    for title, pattern, likelihood, impact, mitigation in _CONTRACTUAL_CLAUSES:
        hit = _find_clause_evidence(tender, pattern)
        if hit:
            page_no, snippet = hit
            risks.append(
                _make_risk(
                    category="contractual",
                    title=title,
                    description=f"Contractual risk clause detected in tender text: '{snippet}'.",
                    likelihood=likelihood,
                    impact=impact,
                    mitigation=mitigation,
                    evidence_reference=f"Page {page_no or '?'}: {snippet}",
                    page_number=page_no,
                )
            )

    # 4. Technical Risks
    tech_assessments = [a for a in eligibility["requirement_assessments"] if a["category"] == "technical"]
    tech_review_or_fail = [a for a in tech_assessments if a["status"] in ("FAIL", "REVIEW")]
    if tech_review_or_fail:
        ratio_unverified = len(tech_review_or_fail) / max(len(tech_assessments), 1)
        risks.append(
            _make_risk(
                category="technical",
                title="Technical Specification Alignment Gaps",
                description=f"{len(tech_review_or_fail)} of {len(tech_assessments)} technical requirement(s) need engineering validation or failed match.",
                likelihood="high" if ratio_unverified >= 0.5 else "medium",
                impact="high" if any(a["mandatory"] for a in tech_review_or_fail) else "medium",
                mitigation="Conduct solution-architect gap review and map third-party OEM/partner components.",
                evidence_reference="; ".join(a["title"] for a in tech_review_or_fail[:3]),
                page_number=tech_review_or_fail[0].get("page_number"),
            )
        )

    # 5. Operational Risks (clauses + concurrent project capacity)
    for title, pattern, likelihood, impact, mitigation in _OPERATIONAL_CLAUSES:
        hit = _find_clause_evidence(tender, pattern)
        if hit:
            page_no, snippet = hit
            risks.append(
                _make_risk(
                    category="operational",
                    title=title,
                    description=f"Operational constraint identified in tender document: '{snippet}'.",
                    likelihood=likelihood,
                    impact=impact,
                    mitigation=mitigation,
                    evidence_reference=f"Page {page_no or '?'}: {snippet}",
                    page_number=page_no,
                )
            )

    ongoing_count = sum(1 for p in (company.projects or []) if p.status == "ongoing")
    if company.max_concurrent_projects and ongoing_count >= company.max_concurrent_projects:
        risks.append(
            _make_risk(
                category="operational",
                title="Concurrent Project Capacity Saturation",
                description=f"Company already has {ongoing_count} ongoing projects against max_concurrent_projects={company.max_concurrent_projects}.",
                likelihood="high",
                impact="high",
                mitigation="Sequence project onboarding or contract vetted delivery partners before award.",
                evidence_reference=f"ongoing_projects={ongoing_count} / max={company.max_concurrent_projects}",
            )
        )

    # 6. Delivery Risks (resource pool & profile completeness)
    headcount = twin_summary["total_resource_headcount"]
    if headcount == 0:
        risks.append(
            _make_risk(
                category="delivery",
                title="Unmapped Delivery Workforce & Resources",
                description="No workforce, equipment, or partner resources are registered in the Company Digital Twin.",
                likelihood="medium",
                impact="medium",
                mitigation="Populate staffing bench, role counts, and availability percentages in Company Profile.",
                evidence_reference="total_resource_headcount = 0",
            )
        )
    else:
        avg_avail = sum(
            (r.availability_pct or 0.0) * (r.count or 1) for r in (company.resources or [])
        ) / max(headcount, 1)
        if avg_avail < 40.0:
            risks.append(
                _make_risk(
                    category="delivery",
                    title="Constrained Resource Availability",
                    description=f"Weighted resource availability is only {avg_avail:.1f}%, creating mobilization risk.",
                    likelihood="high",
                    impact="high",
                    mitigation="Identify backfill hiring or subcontractor capacity prior to bid commitment.",
                    evidence_reference=f"weighted_availability={avg_avail:.1f}% across {headcount} headcount",
                )
            )

    if twin_summary["completeness_score"] < 50.0:
        risks.append(
            _make_risk(
                category="delivery",
                title="Incomplete Company Digital Twin Data",
                description=f"Digital Twin completeness is {twin_summary['completeness_score']}%, reducing analytical certainty.",
                likelihood="medium",
                impact="medium",
                mitigation="Complete missing profile dimensions before finalizing Bid/No-Bid decision.",
                evidence_reference=f"completeness_score={twin_summary['completeness_score']}%",
            )
        )

    # Sort risks highest score first
    risks.sort(key=lambda r: r["risk_score"], reverse=True)

    category_breakdown: dict[str, dict[str, Any]] = {}
    for cat in RISK_CATEGORIES:
        cat_items = [r for r in risks if r["category"] == cat]
        max_sc = max((r["risk_score"] for r in cat_items), default=0.0)
        avg_sc = round(sum(r["risk_score"] for r in cat_items) / len(cat_items), 1) if cat_items else 0.0
        category_breakdown[cat] = {
            "count": len(cat_items),
            "max_score": max_sc,
            "avg_score": avg_sc,
            "highest_severity": _severity_from_score(max_sc) if cat_items else "low",
        }

    severity_counts = {
        "critical": sum(1 for r in risks if r["severity"] == "critical"),
        "high": sum(1 for r in risks if r["severity"] == "high"),
        "medium": sum(1 for r in risks if r["severity"] == "medium"),
        "low": sum(1 for r in risks if r["severity"] == "low"),
    }

    if not risks:
        overall_risk_score = 12.0
    else:
        top_risks = [r["risk_score"] for r in risks[:4]]
        weighted_top = sum(top_risks) / len(top_risks)
        critical_penalty = min(15.0, severity_counts["critical"] * 5.0)
        overall_risk_score = round(min(100.0, weighted_top + critical_penalty), 1)

    overall_risk_level = _severity_from_score(overall_risk_score)
    top_mitigations = []
    seen_mit: set[str] = set()
    for item in risks:
        if item["mitigation"] not in seen_mit:
            seen_mit.add(item["mitigation"])
            top_mitigations.append(item["mitigation"])
        if len(top_mitigations) >= 5:
            break

    return {
        "tender_id": tender.id,
        "tender_title": tender.title,
        "company_id": company.id,
        "company_name": company.name,
        "overall_risk_score": overall_risk_score,
        "overall_risk_level": overall_risk_level,
        "total_risks": len(risks),
        "severity_counts": severity_counts,
        "category_breakdown": category_breakdown,
        "risk_register": risks,
        "top_mitigations": top_mitigations,
        "evaluated_at": datetime.now(timezone.utc),
    }
