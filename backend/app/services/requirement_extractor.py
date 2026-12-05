"""Requirement extraction service for financial, technical, and eligibility clauses."""

from collections.abc import Iterable
import re
from typing import Any

VALID_CATEGORIES = ("financial", "technical", "eligibility")

# Priority order used only when category keyword scores tie.
_CATEGORY_TIE_BREAK_ORDER = ("eligibility", "financial", "technical")

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "financial": (
        "annual turnover",
        "average turnover",
        "turnover",
        "net worth",
        "profitability",
        "audited financial",
        "balance sheet",
        "earnest money",
        "emd",
        "bid security",
        "performance security",
        "bank guarantee",
        "solvency",
        "financial capacity",
        "financial capability",
        "payment terms",
        "bid price",
        "tender fee",
        "credit line",
        "revenue",
        "crore",
        "lakh",
        "million",
        "usd",
        "inr",
        "eur",
    ),
    "technical": (
        "technical specification",
        "architecture",
        "api",
        "cloud",
        "uptime",
        "availability",
        "sla",
        "service level",
        "throughput",
        "latency",
        "scalability",
        "encryption",
        "cybersecurity",
        "security",
        "iso 27001",
        "iso 9001",
        "soc 2",
        "cmmi",
        "compliance",
        "integration",
        "database",
        "software",
        "hardware",
        "deployment",
        "backup",
        "disaster recovery",
        "support",
        "warranty",
        "implementation",
        "methodology",
        "interoperability",
    ),
    "eligibility": (
        "eligibility",
        "eligible",
        "pre-qualification",
        "qualification",
        "years of experience",
        "experience",
        "similar work",
        "similar project",
        "registered company",
        "incorporation",
        "certificate of incorporation",
        "legal entity",
        "blacklisted",
        "debarred",
        "gst",
        "pan",
        "tax registration",
        "consortium",
        "joint venture",
        "authorized partner",
        "oem authorization",
        "power of attorney",
        "past performance",
        "completion certificate",
        "bidder",
    ),
}

_MANDATORY_REGEX = re.compile(
    r"\b(must|shall|mandatory|required|compulsory|essential|minimum|at least|not less than)\b",
    re.IGNORECASE,
)
_NUMERIC_THRESHOLD_REGEX = re.compile(
    r"(\d+(?:\.\d+)?\s*%|\b(?:rs\.?|inr|usd|eur|\$)\s*\d+|\b\d+\s*(?:years?|yrs?|months?|crores?|lakhs?|million)\b)",
    re.IGNORECASE,
)
_LIST_PREFIX_REGEX = re.compile(r"^(?:\d+(?:\.\d+)*[.)]?|[a-zA-Z][.)]|[-•*])\s+")


def _split_into_clauses(page_text: str) -> list[str]:
    """Split page text into clean candidate requirement clauses."""
    if not page_text:
        return []

    raw_chunks: list[str] = []
    for line in page_text.splitlines():
        cleaned = _LIST_PREFIX_REGEX.sub("", line).strip()
        if not cleaned:
            continue
        # Further split multi-sentence lines while preserving decimal numbers/abbreviations.
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", cleaned)
        raw_chunks.extend(s.strip() for s in sentences if s.strip())

    clauses: list[str] = []
    for chunk in raw_chunks:
        normalized = re.sub(r"\s+", " ", chunk).strip()
        if len(normalized) < 25:
            continue
        clauses.append(normalized)
    return clauses


def _match_keywords(clause_lower: str, keywords: tuple[str, ...]) -> list[str]:
    """Return keywords/phrases found in clause_lower using word-boundary awareness."""
    matched: list[str] = []
    for kw in keywords:
        pattern = rf"(?<!\w){re.escape(kw)}(?!\w)"
        if re.search(pattern, clause_lower):
            matched.append(kw)
    return matched


def _build_title(clause: str, max_length: int = 100) -> str:
    """Create a concise readable title from the start of a requirement clause."""
    if len(clause) <= max_length:
        return clause.rstrip(".")
    truncated = clause[: max_length - 3].rsplit(" ", 1)[0].rstrip(",;:-")
    return f"{truncated}..."


def _score_clause(clause: str) -> tuple[str, list[str], bool, float] | None:
    """Classify a clause into a requirement category or return None if non-requirement."""
    clause_lower = clause.lower()
    is_mandatory = bool(_MANDATORY_REGEX.search(clause))
    has_threshold = bool(_NUMERIC_THRESHOLD_REGEX.search(clause))

    matches_by_cat: dict[str, list[str]] = {
        cat: _match_keywords(clause_lower, kws)
        for cat, kws in CATEGORY_KEYWORDS.items()
    }

    best_category = max(
        _CATEGORY_TIE_BREAK_ORDER,
        key=lambda cat: len(matches_by_cat[cat]),
    )
    best_matches = matches_by_cat[best_category]

    if not best_matches:
        return None

    # Require either multiple domain keywords or one domain keyword paired with an obligation/metric.
    if len(best_matches) == 1 and not (is_mandatory or has_threshold):
        return None

    confidence = min(
        0.99,
        round(
            0.45
            + 0.14 * min(len(best_matches), 3)
            + (0.12 if is_mandatory else 0.0)
            + (0.08 if has_threshold else 0.0),
            2,
        ),
    )

    return best_category, best_matches, is_mandatory, confidence


def extract_requirements_from_pages(pages: Iterable[Any]) -> list[dict]:
    """Extract and classify financial, technical, and eligibility requirements from pages."""
    extracted: list[dict] = []
    seen_descriptions: set[str] = set()

    for page in pages:
        if isinstance(page, dict):
            page_number = page.get("page_number")
            text = page.get("text", "")
        else:
            page_number = getattr(page, "page_number", None)
            text = getattr(page, "text", "")

        for clause in _split_into_clauses(text):
            scored = _score_clause(clause)
            if scored is None:
                continue

            dedup_key = clause.lower()
            if dedup_key in seen_descriptions:
                continue
            seen_descriptions.add(dedup_key)

            category, matched_keywords, is_mandatory, confidence = scored
            extracted.append(
                {
                    "category": category,
                    "title": _build_title(clause),
                    "description": clause,
                    "page_number": page_number,
                    "mandatory": is_mandatory,
                    "keywords_matched": matched_keywords,
                    "confidence_score": confidence,
                }
            )

    return extracted


def summarize_requirements(requirements: Iterable[Any]) -> dict[str, int]:
    """Aggregate requirement counts by category and mandatory flag."""
    summary = {
        "total": 0,
        "financial": 0,
        "technical": 0,
        "eligibility": 0,
        "mandatory": 0,
    }

    for req in requirements:
        if isinstance(req, dict):
            category = req.get("category")
            mandatory = bool(req.get("mandatory"))
        else:
            category = getattr(req, "category", None)
            mandatory = bool(getattr(req, "mandatory", False))

        summary["total"] += 1
        if category in VALID_CATEGORIES:
            summary[category] += 1
        if mandatory:
            summary["mandatory"] += 1

    return summary
