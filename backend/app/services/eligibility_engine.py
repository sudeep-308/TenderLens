"""Rule-based Eligibility Assessment Engine comparing Company Digital Twin vs Tender Requirements."""

from dataclasses import dataclass
from datetime import datetime, timezone
import re
from typing import Any

from ..models.company import Company
from ..models.tender import Tender
from .company_twin import build_company_twin_summary

_UNIT_MULTIPLIERS: dict[str, float] = {
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
    "cr": 10_000_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "million": 1_000_000.0,
    "millions": 1_000_000.0,
    "mn": 1_000_000.0,
    "billion": 1_000_000_000.0,
    "billions": 1_000_000_000.0,
    "bn": 1_000_000_000.0,
    "thousand": 1_000.0,
    "thousands": 1_000.0,
    "k": 1_000.0,
}

_CURRENCY_PREFIX_REGEX = re.compile(
    r"(?P<currency>inr|rs\.?|usd|eur|gbp|[\$€£₹])\s*"
    r"(?P<amount>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>crores?|cr|lakhs?|lacs?|millions?|mn|billions?|bn|thousands?|k)?\b",
    re.IGNORECASE,
)

_UNIT_ONLY_AMOUNT_REGEX = re.compile(
    r"\b(?P<amount>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>crores?|cr|lakhs?|lacs?|millions?|mn|billions?|bn)\b",
    re.IGNORECASE,
)

_EXPERIENCE_YEARS_REGEX = re.compile(
    r"(?:(?:at\s+least|minimum(?:\s+of)?|min\.?|not\s+less\s+than)\s+)?"
    r"(?P<years>\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?"
    r"(?:relevant\s+|proven\s+|industry\s+|domain\s+)?(?:experience|standing|existence|operations|track\s+record)"
    r"|(?:experience|standing|track\s+record)\s+(?:of\s+)?(?:at\s+least\s+|minimum\s+)?"
    r"(?P<years_alt>\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)",
    re.IGNORECASE,
)

_PROJECT_COUNT_REGEX = re.compile(
    r"(?:at\s+least|minimum(?:\s+of)?|min\.?)\s+(?P<count>\d+)\s+"
    r"(?:similar\s+|completed\s+|relevant\s+)?(?:projects?|works?|assignments?|contracts?)",
    re.IGNORECASE,
)

_RESOURCE_COUNT_REGEX = re.compile(
    r"(?:at\s+least|minimum(?:\s+of)?|min\.?)\s+(?P<count>\d+)\s+"
    r"(?:qualified\s+|experienced\s+|dedicated\s+|certified\s+)?"
    r"(?:engineers?|developers?|architects?|consultants?|staff|personnel|resources?|experts?|specialists?)",
    re.IGNORECASE,
)

_CERT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ISO 9001", re.compile(r"\biso(?:/iec)?[\s\-]*9001\b", re.IGNORECASE)),
    ("ISO 27001", re.compile(r"\biso(?:/iec)?[\s\-]*27001\b", re.IGNORECASE)),
    ("ISO 20000", re.compile(r"\biso(?:/iec)?[\s\-]*20000\b", re.IGNORECASE)),
    ("ISO 14001", re.compile(r"\biso(?:/iec)?[\s\-]*14001\b", re.IGNORECASE)),
    ("ISO 45001", re.compile(r"\biso(?:/iec)?[\s\-]*45001\b", re.IGNORECASE)),
    ("SOC 2", re.compile(r"\bsoc\s*2\b", re.IGNORECASE)),
    ("CMMI", re.compile(r"\bcmmi(?:\s+level\s*\d)?\b", re.IGNORECASE)),
    ("PCI DSS", re.compile(r"\bpci[\s\-]*dss\b", re.IGNORECASE)),
    ("HIPAA", re.compile(r"\bhipaa\b", re.IGNORECASE)),
    ("GDPR", re.compile(r"\bgdpr\b", re.IGNORECASE)),
)

_TECH_KEYWORDS: tuple[str, ...] = (
    "cloud",
    "rest api",
    "api",
    "software",
    "architecture",
    "cybersecurity",
    "security",
    "integration",
    "database",
    "postgresql",
    "mysql",
    "kubernetes",
    "docker",
    "python",
    "java",
    "react",
    "devops",
    "analytics",
    "ai",
    "machine learning",
    "erp",
    "networking",
    "cctv",
    "sla",
    "uptime",
    "availability",
    "backup",
    "disaster recovery",
    "encryption",
)

_STATUS_PRIORITY = {"FAIL": 2, "REVIEW": 1, "PASS": 0}


@dataclass
class _CheckOutcome:
    """Internal result from a single deterministic eligibility rule."""

    rule_name: str
    status: str
    expected: str
    evidence: str | None
    missing: list[str]
    explanation: str


def _normalize_currency(raw_currency: str | None, unit: str | None) -> str:
    """Normalize detected currency tokens to ISO-like codes."""
    if raw_currency:
        token = raw_currency.lower().rstrip(".")
        if token in {"inr", "rs", "₹"}:
            return "INR"
        if token in {"usd", "$"}:
            return "USD"
        if token in {"eur", "€"}:
            return "EUR"
        if token in {"gbp", "£"}:
            return "GBP"
    if unit and unit.lower() in {"crore", "crores", "cr", "lakh", "lakhs", "lac", "lacs"}:
        return "INR"
    return "INR"


def _extract_monetary_amount(text: str) -> tuple[float, str, str] | None:
    """Extract normalized monetary value, currency code, and original label from text."""
    match = _CURRENCY_PREFIX_REGEX.search(text)
    if match:
        amount = float(match.group("amount").replace(",", ""))
        unit = match.group("unit")
        multiplier = _UNIT_MULTIPLIERS.get(unit.lower(), 1.0) if unit else 1.0
        currency = _normalize_currency(match.group("currency"), unit)
        return amount * multiplier, currency, match.group(0).strip()

    unit_match = _UNIT_ONLY_AMOUNT_REGEX.search(text)
    if unit_match:
        amount = float(unit_match.group("amount").replace(",", ""))
        unit = unit_match.group("unit")
        multiplier = _UNIT_MULTIPLIERS.get(unit.lower(), 1.0)
        currency = _normalize_currency(None, unit)
        return amount * multiplier, currency, unit_match.group(0).strip()

    return None


def _format_money(amount: float, currency: str) -> str:
    """Format monetary values cleanly for human-readable explanations."""
    return f"{currency} {amount:,.2f}".rstrip("0").rstrip(".")


def _resolve_company_turnover(company: Company) -> tuple[float | None, str]:
    """Return company annual turnover or average from turnover history if available."""
    if company.annual_turnover is not None:
        return float(company.annual_turnover), "company.annual_turnover"
    history = company.annual_turnover_history or {}
    numeric_values = [
        float(val) for val in history.values() if isinstance(val, (int, float))
    ]
    if numeric_values:
        avg_val = round(sum(numeric_values) / len(numeric_values), 2)
        return avg_val, "average of company.annual_turnover_history"
    return None, ""


def _resolve_company_experience_years(company: Company) -> tuple[float | None, str]:
    """Return years of experience directly or derived from incorporation_year."""
    if company.years_of_experience is not None:
        return float(company.years_of_experience), "company.years_of_experience"
    if company.incorporation_year is not None:
        current_year = datetime.now(timezone.utc).year
        derived = max(0, current_year - company.incorporation_year)
        return float(derived), f"derived from incorporation_year ({company.incorporation_year})"
    return None, ""


def _compare_monetary_threshold(
    rule_name: str,
    expected_label: str,
    required_amount: float,
    required_currency: str,
    company_amount: float | None,
    company_currency: str,
    evidence_source: str,
    missing_field_label: str,
) -> _CheckOutcome:
    """Compare a monetary requirement threshold against a company financial attribute."""
    if company_amount is None:
        return _CheckOutcome(
            rule_name=rule_name,
            status="REVIEW",
            expected=expected_label,
            evidence=None,
            missing=[missing_field_label],
            explanation=(
                f"Requirement specifies {expected_label}, but {missing_field_label} "
                "is not populated in the Company Digital Twin."
            ),
        )

    if company_currency.upper() != required_currency.upper():
        return _CheckOutcome(
            rule_name=rule_name,
            status="REVIEW",
            expected=expected_label,
            evidence=f"{evidence_source} = {_format_money(company_amount, company_currency)}",
            missing=[f"FX conversion verification ({company_currency} to {required_currency})"],
            explanation=(
                f"Requirement is denominated in {required_currency} while company profile "
                f"uses {company_currency}; manual currency conversion review is required."
            ),
        )

    evidence = f"{evidence_source} = {_format_money(company_amount, company_currency)}"
    if company_amount >= required_amount:
        return _CheckOutcome(
            rule_name=rule_name,
            status="PASS",
            expected=expected_label,
            evidence=evidence,
            missing=[],
            explanation=(
                f"Company meets threshold: {evidence} satisfies {expected_label}."
            ),
        )

    shortfall = required_amount - company_amount
    return _CheckOutcome(
        rule_name=rule_name,
        status="FAIL",
        expected=expected_label,
        evidence=evidence,
        missing=[],
        explanation=(
            f"Company falls short by {_format_money(shortfall, required_currency)}: "
            f"{evidence} is below {expected_label}."
        ),
    )


def _check_turnover(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate annual/average turnover requirements."""
    if not any(kw in text.lower() for kw in ("turnover", "revenue")):
        return None

    parsed = _extract_monetary_amount(text)
    company_turnover, source = _resolve_company_turnover(company)
    if parsed is None:
        if company_turnover is not None:
            return _CheckOutcome(
                rule_name="annual_turnover_check",
                status="REVIEW",
                expected="Annual turnover requirement (exact threshold not parsed)",
                evidence=f"{source} = {_format_money(company_turnover, company.turnover_currency)}",
                missing=["Confirm exact turnover threshold from tender clause"],
                explanation="Turnover clause detected without a parseable monetary figure.",
            )
        return _CheckOutcome(
            rule_name="annual_turnover_check",
            status="REVIEW",
            expected="Annual turnover requirement",
            evidence=None,
            missing=["company.annual_turnover"],
            explanation="Turnover requirement detected and company turnover is missing.",
        )

    required_amount, required_currency, raw_label = parsed
    return _compare_monetary_threshold(
        rule_name="annual_turnover_threshold",
        expected_label=f"Minimum annual turnover >= {_format_money(required_amount, required_currency)} ({raw_label})",
        required_amount=required_amount,
        required_currency=required_currency,
        company_amount=company_turnover,
        company_currency=company.turnover_currency,
        evidence_source=source,
        missing_field_label="company.annual_turnover",
    )


def _check_emd_or_security(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate Earnest Money Deposit (EMD), bid security, or bank guarantee capacity."""
    lower = text.lower()
    if not any(
        kw in lower
        for kw in ("earnest money", "emd", "bid security", "performance security", "bank guarantee", "credit line")
    ):
        return None

    is_emd = any(kw in lower for kw in ("earnest money", "emd", "bid security"))
    capacity_value = company.max_emd_capacity if is_emd else company.credit_limit
    field_name = "company.max_emd_capacity" if is_emd else "company.credit_limit"
    if capacity_value is None and company.liquid_assets is not None:
        capacity_value = company.liquid_assets
        field_name = "company.liquid_assets"

    parsed = _extract_monetary_amount(text)
    if parsed is None:
        return _CheckOutcome(
            rule_name="emd_security_capacity",
            status="REVIEW",
            expected="EMD / Bank Guarantee security requirement",
            evidence=(
                f"{field_name} = {_format_money(capacity_value, company.turnover_currency)}"
                if capacity_value is not None
                else None
            ),
            missing=[] if capacity_value is not None else [field_name],
            explanation="Security/EMD clause detected without a specific monetary figure; verify bid security instrument.",
        )

    required_amount, required_currency, raw_label = parsed
    return _compare_monetary_threshold(
        rule_name="emd_security_capacity",
        expected_label=f"Bid security / guarantee capacity >= {_format_money(required_amount, required_currency)} ({raw_label})",
        required_amount=required_amount,
        required_currency=required_currency,
        company_amount=capacity_value,
        company_currency=company.turnover_currency,
        evidence_source=field_name,
        missing_field_label=field_name,
    )


def _check_net_worth(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate net worth and solvency requirements."""
    lower = text.lower()
    if not any(kw in lower for kw in ("net worth", "solvency")):
        return None

    parsed = _extract_monetary_amount(text)
    if parsed is not None:
        required_amount, required_currency, raw_label = parsed
        return _compare_monetary_threshold(
            rule_name="net_worth_threshold",
            expected_label=f"Net worth >= {_format_money(required_amount, required_currency)} ({raw_label})",
            required_amount=required_amount,
            required_currency=required_currency,
            company_amount=company.net_worth,
            company_currency=company.turnover_currency,
            evidence_source="company.net_worth",
            missing_field_label="company.net_worth",
        )

    if company.net_worth is None:
        return _CheckOutcome(
            rule_name="net_worth_positive_check",
            status="REVIEW",
            expected="Positive net worth / solvency",
            evidence=None,
            missing=["company.net_worth"],
            explanation="Requirement references net worth/solvency, but company.net_worth is missing.",
        )

    evidence = f"company.net_worth = {_format_money(company.net_worth, company.turnover_currency)}"
    if company.net_worth > 0:
        return _CheckOutcome(
            rule_name="net_worth_positive_check",
            status="PASS",
            expected="Positive net worth",
            evidence=evidence,
            missing=[],
            explanation=f"Company demonstrates positive net worth ({evidence}).",
        )

    return _CheckOutcome(
        rule_name="net_worth_positive_check",
        status="FAIL",
        expected="Positive net worth",
        evidence=evidence,
        missing=[],
        explanation=f"Company net worth is non-positive ({evidence}).",
    )


def _check_audited_financials(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate audited financial statement requirements."""
    lower = text.lower()
    if not any(kw in lower for kw in ("audited financial", "balance sheet", "audited account")):
        return None

    if company.audited_financials_available:
        return _CheckOutcome(
            rule_name="audited_financials_check",
            status="PASS",
            expected="Audited financial statements / balance sheets available",
            evidence="company.audited_financials_available = True",
            missing=[],
            explanation="Company Digital Twin confirms audited financial statements are available.",
        )
    return _CheckOutcome(
        rule_name="audited_financials_check",
        status="REVIEW",
        expected="Audited financial statements / balance sheets available",
        evidence="company.audited_financials_available = False",
        missing=["Audited financial statements / balance sheets"],
        explanation="Audited financials are not marked available in the Company Digital Twin.",
    )


def _check_years_of_experience(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate minimum years of experience clauses."""
    match = _EXPERIENCE_YEARS_REGEX.search(text)
    if not match:
        return None

    years_str = match.group("years") or match.group("years_alt")
    required_years = float(years_str)
    company_years, source = _resolve_company_experience_years(company)

    expected = f"Minimum {required_years:g} years of experience"
    if company_years is None:
        return _CheckOutcome(
            rule_name="years_of_experience",
            status="REVIEW",
            expected=expected,
            evidence=None,
            missing=["company.years_of_experience"],
            explanation=f"Requirement asks for {expected}, but company experience is not recorded.",
        )

    evidence = f"{source} = {company_years:g} years"
    if company_years >= required_years:
        return _CheckOutcome(
            rule_name="years_of_experience",
            status="PASS",
            expected=expected,
            evidence=evidence,
            missing=[],
            explanation=f"Company satisfies experience requirement ({evidence} >= {required_years:g} years).",
        )

    return _CheckOutcome(
        rule_name="years_of_experience",
        status="FAIL",
        expected=expected,
        evidence=evidence,
        missing=[],
        explanation=f"Insufficient experience: {evidence} is below required {required_years:g} years.",
    )


def _check_registration(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate legal registration / incorporation requirements."""
    lower = text.lower()
    if not any(
        kw in lower
        for kw in ("registered company", "incorporation", "certificate of incorporation", "legal entity")
    ):
        return None

    parts: list[str] = []
    if company.registration_number:
        parts.append(f"registration_number={company.registration_number}")
    if company.legal_structure:
        parts.append(f"legal_structure={company.legal_structure}")

    if parts:
        return _CheckOutcome(
            rule_name="company_registration_check",
            status="PASS",
            expected="Registered legal entity",
            evidence=", ".join(parts),
            missing=[],
            explanation=f"Company registration verified ({', '.join(parts)}).",
        )

    return _CheckOutcome(
        rule_name="company_registration_check",
        status="REVIEW",
        expected="Registered legal entity",
        evidence=None,
        missing=["company.registration_number or company.legal_structure"],
        explanation="Registration/incorporation details are missing from the Company Digital Twin.",
    )


def _check_tax_registration(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate GST / PAN / VAT tax registration clauses."""
    lower = text.lower()
    if not any(re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", lower) for kw in ("gst", "pan", "tax registration", "vat")):
        return None

    if company.tax_id:
        return _CheckOutcome(
            rule_name="tax_registration_check",
            status="PASS",
            expected="Valid tax registration (GST/PAN/VAT)",
            evidence=f"company.tax_id = {company.tax_id}",
            missing=[],
            explanation=f"Tax registration present in Digital Twin ({company.tax_id}).",
        )
    return _CheckOutcome(
        rule_name="tax_registration_check",
        status="REVIEW",
        expected="Valid tax registration (GST/PAN/VAT)",
        evidence=None,
        missing=["company.tax_id"],
        explanation="Tax registration ID (GST/PAN/VAT) is not populated in the Company Digital Twin.",
    )


def _check_blacklist(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate non-blacklisting / non-debarment requirements."""
    lower = text.lower()
    if not any(kw in lower for kw in ("blacklisted", "debarred", "debarment")):
        return None

    if company.is_blacklisted:
        return _CheckOutcome(
            rule_name="non_blacklisted_status",
            status="FAIL",
            expected="Bidder must not be blacklisted or debarred",
            evidence="company.is_blacklisted = True",
            missing=[],
            explanation="Company is flagged as blacklisted/debarred in its Digital Twin.",
        )
    return _CheckOutcome(
        rule_name="non_blacklisted_status",
        status="PASS",
        expected="Bidder must not be blacklisted or debarred",
        evidence="company.is_blacklisted = False",
        missing=[],
        explanation="Company Digital Twin indicates clean standing (not blacklisted/debarred).",
    )


def _cert_matches(required_cert: str, company_certs: list[str]) -> str | None:
    """Match a canonical certification label against company certifications."""
    req_norm = re.sub(r"[^a-z0-9]", "", required_cert.lower())
    for cert in company_certs:
        cert_norm = re.sub(r"[^a-z0-9]", "", cert.lower())
        if req_norm in cert_norm:
            return cert
        if req_norm.startswith("iso") and cert_norm.startswith("iso"):
            req_digits = re.sub(r"\D", "", req_norm)
            if req_digits and req_digits in cert_norm:
                return cert
    return None


def _check_certifications(
    text: str,
    twin_summary: dict[str, Any],
    mandatory: bool,
) -> _CheckOutcome | None:
    """Evaluate ISO, SOC 2, CMMI, and compliance certification requirements."""
    required_certs = [
        label for label, pattern in _CERT_PATTERNS if pattern.search(text)
    ]
    if not required_certs:
        return None

    company_certs: list[str] = twin_summary.get("all_certifications", [])
    expected = f"Required certifications: {', '.join(required_certs)}"

    if not company_certs:
        return _CheckOutcome(
            rule_name="certification_match",
            status="REVIEW",
            expected=expected,
            evidence=None,
            missing=[f"Certification proof: {cert}" for cert in required_certs],
            explanation="No certifications are recorded in the Company Digital Twin; upload/add certification records.",
        )

    matched: list[str] = []
    missing_certs: list[str] = []
    for req_cert in required_certs:
        hit = _cert_matches(req_cert, company_certs)
        if hit:
            matched.append(hit)
        else:
            missing_certs.append(req_cert)

    evidence = f"Company certifications: {', '.join(company_certs)}"
    if not missing_certs:
        return _CheckOutcome(
            rule_name="certification_match",
            status="PASS",
            expected=expected,
            evidence=evidence,
            missing=[],
            explanation=f"All required certifications matched ({', '.join(matched)}).",
        )

    status = "FAIL" if mandatory else "REVIEW"
    return _CheckOutcome(
        rule_name="certification_match",
        status=status,
        expected=expected,
        evidence=evidence,
        missing=[f"Missing certification: {cert}" for cert in missing_certs],
        explanation=(
            f"Missing required certification(s): {', '.join(missing_certs)}. "
            f"Recorded certifications: {', '.join(company_certs)}."
        ),
    )


def _check_similar_projects(
    text: str,
    company: Company,
    twin_summary: dict[str, Any],
) -> _CheckOutcome | None:
    """Evaluate similar project experience, project value, and completion certificates."""
    lower = text.lower()
    if not any(
        kw in lower
        for kw in ("similar work", "similar project", "past performance", "completion certificate")
    ):
        return None

    projects = company.projects or []
    completed_projects = [p for p in projects if p.status == "completed"]
    count_match = _PROJECT_COUNT_REGEX.search(text)
    required_count = int(count_match.group("count")) if count_match else 1
    parsed_value = _extract_monetary_amount(text)
    needs_cert = "completion certificate" in lower

    expected_parts = [f"At least {required_count} completed similar project(s)"]
    if parsed_value:
        expected_parts.append(f"value >= {_format_money(parsed_value[0], parsed_value[1])}")
    if needs_cert:
        expected_parts.append("completion certificate available")
    expected = "; ".join(expected_parts)

    if not projects:
        return _CheckOutcome(
            rule_name="similar_project_experience",
            status="REVIEW",
            expected=expected,
            evidence=None,
            missing=["Past project records in Company Digital Twin"],
            explanation="Similar work / project history required, but no projects are recorded in the Digital Twin.",
        )

    evidence = (
        f"completed_projects={len(completed_projects)}, "
        f"max_project_value={_format_money(twin_summary['max_single_project_value'], company.turnover_currency)}"
    )

    if len(completed_projects) < required_count:
        return _CheckOutcome(
            rule_name="similar_project_experience",
            status="FAIL",
            expected=expected,
            evidence=evidence,
            missing=[],
            explanation=(
                f"Company has {len(completed_projects)} completed project(s), below required {required_count}."
            ),
        )

    if parsed_value is not None:
        req_val, req_curr, _ = parsed_value
        matching_value_projects = [
            p
            for p in completed_projects
            if p.contract_value is not None
            and p.currency.upper() == req_curr.upper()
            and p.contract_value >= req_val
        ]
        if not matching_value_projects:
            has_currency_mismatch = any(
                p.contract_value is not None and p.currency.upper() != req_curr.upper()
                for p in completed_projects
            )
            if has_currency_mismatch:
                return _CheckOutcome(
                    rule_name="similar_project_experience",
                    status="REVIEW",
                    expected=expected,
                    evidence=evidence,
                    missing=[f"FX conversion verification to {req_curr} for project contract values"],
                    explanation="Project contract values use a different currency than the tender threshold.",
                )
            return _CheckOutcome(
                rule_name="similar_project_experience",
                status="FAIL",
                expected=expected,
                evidence=evidence,
                missing=[],
                explanation=(
                    f"No completed project meets the single-project value threshold of "
                    f"{_format_money(req_val, req_curr)}."
                ),
            )

    if needs_cert and not any(p.completion_certificate_available for p in completed_projects):
        return _CheckOutcome(
            rule_name="similar_project_experience",
            status="REVIEW",
            expected=expected,
            evidence=evidence,
            missing=["Client completion certificate for completed project(s)"],
            explanation="Completed projects exist, but none have completion_certificate_available marked True.",
        )

    return _CheckOutcome(
        rule_name="similar_project_experience",
        status="PASS",
        expected=expected,
        evidence=evidence,
        missing=[],
        explanation=f"Completed project track record satisfies criteria ({evidence}).",
    )


def _check_resources(
    text: str,
    twin_summary: dict[str, Any],
) -> _CheckOutcome | None:
    """Evaluate explicit manpower / technical resource headcount clauses."""
    match = _RESOURCE_COUNT_REGEX.search(text)
    if not match:
        return None

    required_count = int(match.group("count"))
    headcount = int(twin_summary.get("total_resource_headcount", 0))
    expected = f"Minimum {required_count} qualified resource(s)"

    if headcount == 0:
        return _CheckOutcome(
            rule_name="resource_headcount",
            status="REVIEW",
            expected=expected,
            evidence=None,
            missing=["Company resource records"],
            explanation=f"Requirement specifies {expected}, but no resources are recorded in the Digital Twin.",
        )

    evidence = f"total_resource_headcount = {headcount}"
    if headcount >= required_count:
        return _CheckOutcome(
            rule_name="resource_headcount",
            status="PASS",
            expected=expected,
            evidence=evidence,
            missing=[],
            explanation=f"Available resource pool meets requirement ({evidence} >= {required_count}).",
        )

    return _CheckOutcome(
        rule_name="resource_headcount",
        status="FAIL",
        expected=expected,
        evidence=evidence,
        missing=[],
        explanation=f"Resource pool ({headcount}) is below required {required_count}.",
    )


def _check_geography(text: str, company: Company) -> _CheckOutcome | None:
    """Evaluate onsite/remote delivery and regional presence clauses."""
    lower = text.lower()
    mentions_onsite = bool(re.search(r"\b(?:on-?site|local office|local presence)\b", lower))
    mentions_remote = bool(re.search(r"\bremote\b", lower))
    if not (mentions_onsite or mentions_remote):
        return None

    regions = company.operating_regions or []
    locations = company.delivery_locations or []
    evidence_parts = [
        f"supports_onsite={company.supports_onsite}",
        f"supports_remote={company.supports_remote}",
    ]
    if regions:
        evidence_parts.append(f"regions={', '.join(regions)}")
    if locations:
        evidence_parts.append(f"locations={', '.join(locations)}")
    evidence = "; ".join(evidence_parts)

    if mentions_onsite and not company.supports_onsite:
        return _CheckOutcome(
            rule_name="geographical_presence",
            status="FAIL",
            expected="Onsite / local delivery capability",
            evidence=evidence,
            missing=[],
            explanation="Tender requires onsite/local delivery, but company.supports_onsite is False.",
        )

    if "local office" in lower and not (locations or company.headquarters_location):
        return _CheckOutcome(
            rule_name="geographical_presence",
            status="REVIEW",
            expected="Local office presence",
            evidence=evidence,
            missing=["Verify local office in tender jurisdiction"],
            explanation="Tender asks for local office presence; verify delivery_locations against tender region.",
        )

    return _CheckOutcome(
        rule_name="geographical_presence",
        status="PASS",
        expected="Delivery mode / regional capability",
        evidence=evidence,
        missing=[],
        explanation=f"Delivery capability confirmed ({evidence}).",
    )


def _check_technical_capabilities(text: str, company: Company) -> _CheckOutcome | None:
    """Match technical requirement keywords against Company Digital Twin capabilities."""
    lower = text.lower()
    req_keywords = [
        kw for kw in _TECH_KEYWORDS if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", lower)
    ]
    if not req_keywords:
        return None

    profile_tokens: list[str] = []
    if company.capabilities:
        profile_tokens.append(company.capabilities)
    profile_tokens.extend(company.technical_domains or [])
    profile_tokens.extend(company.tech_stack or [])
    profile_tokens.extend(company.service_offerings or [])
    for resource in company.resources or []:
        profile_tokens.extend(resource.skill_tags or [])
    for project in company.projects or []:
        profile_tokens.extend(project.technologies_used or [])
        if project.domain:
            profile_tokens.append(project.domain)

    combined_profile = " ".join(str(item) for item in profile_tokens).lower()
    expected = f"Technical capability covering: {', '.join(req_keywords)}"

    if not combined_profile.strip():
        return _CheckOutcome(
            rule_name="technical_capability_match",
            status="REVIEW",
            expected=expected,
            evidence=None,
            missing=["company.capabilities, technical_domains, or tech_stack"],
            explanation="Technical profile fields are empty in the Company Digital Twin.",
        )

    matched = [
        kw
        for kw in req_keywords
        if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", combined_profile)
        or (kw == "rest api" and "api" in combined_profile)
    ]
    if matched:
        return _CheckOutcome(
            rule_name="technical_capability_match",
            status="PASS",
            expected=expected,
            evidence=f"Matched capabilities in Digital Twin: {', '.join(matched)}",
            missing=[],
            explanation=(
                f"Company technical profile matches requirement concepts ({', '.join(matched)})."
            ),
        )

    return _CheckOutcome(
        rule_name="technical_capability_match",
        status="REVIEW",
        expected=expected,
        evidence="Technical profile populated, but no direct keyword overlap found",
        missing=[f"Confirm technical capability for: {', '.join(req_keywords)}"],
        explanation=(
            f"Company profile did not explicitly mention {', '.join(req_keywords)}; "
            "engineering review recommended."
        ),
    )


def _evaluate_requirement(
    requirement: Any,
    company: Company,
    twin_summary: dict[str, Any],
) -> dict[str, Any]:
    """Run all applicable deterministic rules against one extracted Requirement."""
    text = getattr(requirement, "description", "") or ""
    mandatory = bool(getattr(requirement, "mandatory", True))
    page_number = getattr(requirement, "page_number", None)

    checks = [
        _check_blacklist(text, company),
        _check_turnover(text, company),
        _check_emd_or_security(text, company),
        _check_net_worth(text, company),
        _check_audited_financials(text, company),
        _check_years_of_experience(text, company),
        _check_registration(text, company),
        _check_tax_registration(text, company),
        _check_certifications(text, twin_summary, mandatory),
        _check_similar_projects(text, company, twin_summary),
        _check_resources(text, twin_summary),
        _check_geography(text, company),
        _check_technical_capabilities(text, company),
    ]
    active_checks = [item for item in checks if item is not None]

    if not active_checks:
        return {
            "requirement_id": requirement.id,
            "category": requirement.category,
            "title": requirement.title,
            "description": text,
            "page_number": page_number,
            "mandatory": mandatory,
            "rule_matched": "qualitative_document_review",
            "status": "REVIEW",
            "expected_requirement": "Manual compliance / supporting document verification",
            "company_evidence": None,
            "missing_evidence": ["Supporting compliance verification for this clause"],
            "explanation": (
                f"Page {page_number or '?'}: Clause requires manual/document verification "
                "not covered by automated Digital Twin attributes."
            ),
        }

    overall_check = max(active_checks, key=lambda c: _STATUS_PRIORITY[c.status])
    combined_missing: list[str] = []
    seen_missing: set[str] = set()
    evidence_items: list[str] = []
    explanations: list[str] = []

    for check in active_checks:
        if check.evidence and check.evidence not in evidence_items:
            evidence_items.append(check.evidence)
        for missing_item in check.missing:
            key = missing_item.lower()
            if key not in seen_missing:
                seen_missing.add(key)
                combined_missing.append(missing_item)
        explanations.append(check.explanation)

    page_prefix = f"Page {page_number}: " if page_number is not None else ""
    return {
        "requirement_id": requirement.id,
        "category": requirement.category,
        "title": requirement.title,
        "description": text,
        "page_number": page_number,
        "mandatory": mandatory,
        "rule_matched": ", ".join(c.rule_name for c in active_checks),
        "status": overall_check.status,
        "expected_requirement": " | ".join(c.expected for c in active_checks),
        "company_evidence": "; ".join(evidence_items) if evidence_items else None,
        "missing_evidence": combined_missing,
        "explanation": page_prefix + " ".join(explanations),
    }


def assess_company_eligibility(company: Company, tender: Tender) -> dict[str, Any]:
    """Evaluate a Company Digital Twin against all extracted requirements of a Tender."""
    twin_summary = build_company_twin_summary(company)
    requirements = list(tender.requirements or [])

    assessments = [
        _evaluate_requirement(req, company, twin_summary) for req in requirements
    ]

    total = len(assessments)
    mandatory_items = [a for a in assessments if a["mandatory"]]
    optional_items = [a for a in assessments if not a["mandatory"]]

    passed_count = sum(1 for a in assessments if a["status"] == "PASS")
    failed_count = sum(1 for a in assessments if a["status"] == "FAIL")
    review_count = sum(1 for a in assessments if a["status"] == "REVIEW")

    mandatory_passed = sum(1 for a in mandatory_items if a["status"] == "PASS")
    mandatory_failed = sum(1 for a in mandatory_items if a["status"] == "FAIL")
    mandatory_review = sum(1 for a in mandatory_items if a["status"] == "REVIEW")

    blocking_issues: list[str] = []
    if company.is_blacklisted:
        blocking_issues.append("Company is marked as blacklisted/debarred in its Digital Twin.")
    for item in mandatory_items:
        if item["status"] == "FAIL":
            blocking_issues.append(f"[Req #{item['requirement_id']}] {item['title']}: {item['explanation']}")

    if company.is_blacklisted or mandatory_failed > 0:
        overall_status = "FAIL"
    elif total == 0 or mandatory_review > 0:
        overall_status = "REVIEW"
    else:
        overall_status = "PASS"

    if total == 0 or company.is_blacklisted:
        eligibility_score = 0.0
    else:
        weight_map = {"PASS": 1.0, "REVIEW": 0.5, "FAIL": 0.0}
        weighted_points = 0.0
        max_points = 0.0
        for item in assessments:
            weight = 2.0 if item["mandatory"] else 1.0
            max_points += weight
            weighted_points += weight * weight_map[item["status"]]
        eligibility_score = round((weighted_points / max_points) * 100.0, 1)

    dedup_missing: list[str] = []
    seen_missing: set[str] = set()
    for item in assessments:
        for missing_entry in item["missing_evidence"]:
            key = missing_entry.lower()
            if key not in seen_missing:
                seen_missing.add(key)
                dedup_missing.append(missing_entry)

    recommendations: list[str] = []
    if company.is_blacklisted:
        recommendations.append("Resolve debarment/blacklisting status before participating in tenders.")
    if total == 0:
        recommendations.append("Reprocess the tender PDF or verify requirement extraction before bidding.")
    if mandatory_failed > 0:
        recommendations.append(
            "Address mandatory eligibility failures (e.g., via consortium/JV partner if allowed by the RFP) or consider No-Bid."
        )
    if dedup_missing:
        recommendations.append(
            "Complete missing Company Digital Twin fields and attach supporting compliance documents to resolve REVIEW items."
        )
    if overall_status == "PASS" and not dedup_missing:
        recommendations.append(
            "All mandatory requirements passed; proceed to Phase 2 Risk Analysis and Competitiveness Scoring."
        )

    if total == 0:
        executive_summary = (
            f"Manual review required for '{company.name}' on '{tender.title}': "
            "no extracted requirements were found on the tender."
        )
    elif overall_status == "PASS":
        executive_summary = (
            f"'{company.name}' is ELIGIBLE (PASS) for '{tender.title}': "
            f"all {len(mandatory_items)} mandatory requirement(s) passed "
            f"(overall score {eligibility_score}/100)."
        )
    elif overall_status == "FAIL":
        executive_summary = (
            f"'{company.name}' is NOT ELIGIBLE (FAIL) for '{tender.title}': "
            f"{len(blocking_issues)} blocking issue(s) identified across mandatory criteria "
            f"(overall score {eligibility_score}/100)."
        )
    else:
        executive_summary = (
            f"'{company.name}' requires REVIEW for '{tender.title}': "
            f"{mandatory_passed} mandatory passed, {mandatory_review} mandatory need evidence/verification "
            f"(overall score {eligibility_score}/100)."
        )

    return {
        "tender_id": tender.id,
        "tender_title": tender.title,
        "company_id": company.id,
        "company_name": company.name,
        "eligibility_status": overall_status,
        "eligibility_score": eligibility_score,
        "company_twin_completeness": twin_summary["completeness_score"],
        "company_readiness_status": twin_summary["readiness_status"],
        "summary": {
            "total_requirements": total,
            "mandatory_requirements": len(mandatory_items),
            "optional_requirements": len(optional_items),
            "passed_count": passed_count,
            "failed_count": failed_count,
            "review_count": review_count,
            "mandatory_passed": mandatory_passed,
            "mandatory_failed": mandatory_failed,
            "mandatory_review": mandatory_review,
        },
        "blocking_issues": blocking_issues,
        "missing_evidence": dedup_missing,
        "recommendations": recommendations,
        "executive_summary": executive_summary,
        "requirement_assessments": assessments,
        "evaluated_at": datetime.now(timezone.utc),
    }
