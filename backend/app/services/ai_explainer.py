"""AI Explanation & Traceable Evidence Engine (with optional OpenAI enhancement and deterministic fallback)."""

import json
import logging
from typing import Any

from ..config import settings

logger = logging.getLogger(__name__)


def _build_evidence_citations(
    eligibility: dict[str, Any],
    risks: dict[str, Any],
    competitiveness: dict[str, Any],
) -> list[dict[str, Any]]:
    """Collect traceable, grounded evidence citations across tender clauses and company metrics."""
    citations: list[dict[str, Any]] = []

    for item in eligibility.get("requirement_assessments", [])[:6]:
        citations.append(
            {
                "topic": item["title"],
                "pillar": "eligibility",
                "reference": f"Page {item['page_number'] or '?'} · Req #{item['requirement_id']}",
                "quote_or_metric": item.get("company_evidence")
                or (item.get("missing_evidence") or ["Manual verification needed"])[0],
                "impact": item["status"],
            }
        )

    for risk in risks.get("risk_register", [])[:5]:
        citations.append(
            {
                "topic": risk["title"],
                "pillar": "risk",
                "reference": risk.get("evidence_reference") or f"Category: {risk['category']}",
                "quote_or_metric": f"Severity: {risk['severity'].upper()} ({risk['risk_score']}/100)",
                "impact": risk["severity"].upper(),
            }
        )

    for dim in competitiveness.get("dimension_breakdown", [])[:4]:
        citations.append(
            {
                "topic": dim["label"],
                "pillar": "competitiveness",
                "reference": f"Weight {int(dim['weight'] * 100)}%",
                "quote_or_metric": f"Score {dim['score']}/100 (contribution +{dim['weighted_contribution']})",
                "impact": "STRENGTH" if dim["score"] >= 70 else "GAP" if dim["score"] < 55 else "NEUTRAL",
            }
        )

    return citations


def _deterministic_explanation(
    decision: dict[str, Any],
    eligibility: dict[str, Any],
    risks: dict[str, Any],
    competitiveness: dict[str, Any],
) -> dict[str, Any]:
    """Generate structured, grounded explanations solely from verified analytical outputs."""
    verdict = decision["recommendation"]
    company_name = decision["company_name"]
    tender_title = decision["tender_title"]

    executive_narrative = (
        f"Based on automated analysis of '{tender_title}' against '{company_name}', "
        f"TenderLens recommends **{verdict}** with {decision['confidence_score']}% confidence "
        f"(Composite Bid Index: {decision['composite_bid_index']}/100). "
        f"Eligibility is {eligibility['eligibility_status']} ({eligibility['eligibility_score']}/100), "
        f"overall risk exposure is {risks['overall_risk_level'].upper()} ({risks['overall_risk_score']}/100), "
        f"and bid competitiveness is rated '{competitiveness['competitive_tier']}' at {competitiveness['competitiveness_score']}/100."
    )

    summary = eligibility["summary"]
    eligibility_explanation = (
        f"Evaluated {summary['total_requirements']} extracted requirements "
        f"({summary['mandatory_requirements']} mandatory). "
        f"{summary['passed_count']} passed, {summary['failed_count']} failed, and {summary['review_count']} require verification. "
        + (
            f"Blocking mandatory issues: {'; '.join(eligibility['blocking_issues'][:2])}."
            if eligibility["blocking_issues"]
            else "No mandatory eligibility disqualifiers were triggered."
        )
    )

    sev = risks["severity_counts"]
    risk_explanation = (
        f"Identified {risks['total_risks']} risk item(s) across 6 operational and commercial categories "
        f"({sev['critical']} critical, {sev['high']} high, {sev['medium']} medium, {sev['low']} low). "
        + (
            f"Top mitigation priority: {risks['top_mitigations'][0]}"
            if risks["top_mitigations"]
            else "Risk exposure remains within normal operational tolerances."
        )
    )

    pricing = competitiveness["pricing_intelligence"]
    competitiveness_explanation = (
        f"Competitiveness scored {competitiveness['competitiveness_score']}/100 with an estimated "
        f"{competitiveness['win_probability_pct']}% win probability. "
        f"Pricing intelligence suggests a '{pricing['pricing_posture']}' posture with a target margin of "
        f"{pricing['recommended_margin_pct']}%."
    )

    recommendation_rationale = " ".join(decision["key_reasons"])

    return {
        "generation_mode": "deterministic_grounded",
        "executive_narrative": executive_narrative,
        "eligibility_explanation": eligibility_explanation,
        "risk_explanation": risk_explanation,
        "competitiveness_explanation": competitiveness_explanation,
        "recommendation_rationale": recommendation_rationale,
        "evidence_citations": _build_evidence_citations(eligibility, risks, competitiveness),
    }


def _try_llm_refinement(
    base_explanation: dict[str, Any],
    decision: dict[str, Any],
    eligibility: dict[str, Any],
    risks: dict[str, Any],
    competitiveness: dict[str, Any],
) -> dict[str, Any] | None:
    """Optionally enrich narrative sections via OpenAI if OPENAI_API_KEY is configured."""
    if not settings.OPENAI_API_KEY:
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=15.0)
        facts = {
            "tender_title": decision["tender_title"],
            "company_name": decision["company_name"],
            "recommendation": decision["recommendation"],
            "confidence_score": decision["confidence_score"],
            "eligibility": {
                "status": eligibility["eligibility_status"],
                "score": eligibility["eligibility_score"],
                "blocking_issues": eligibility["blocking_issues"][:4],
                "missing_evidence": eligibility["missing_evidence"][:4],
            },
            "risk": {
                "overall_score": risks["overall_risk_score"],
                "level": risks["overall_risk_level"],
                "top_risks": [r["title"] for r in risks["risk_register"][:4]],
                "top_mitigations": risks["top_mitigations"][:3],
            },
            "competitiveness": {
                "score": competitiveness["competitiveness_score"],
                "win_probability_pct": competitiveness["win_probability_pct"],
                "strengths": competitiveness["strengths"][:3],
                "gaps": competitiveness["gaps"][:3],
                "pricing": competitiveness["pricing_intelligence"],
            },
        }
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an enterprise bid intelligence analyst. Using ONLY the provided JSON facts, "
                        "return a JSON object with keys: executive_narrative, eligibility_explanation, "
                        "risk_explanation, competitiveness_explanation, recommendation_rationale. "
                        "Be concise, factual, and never invent numbers or facts not in the input."
                    ),
                },
                {"role": "user", "content": json.dumps(facts)},
            ],
            temperature=0.2,
        )
        content = response.choices[0].message.content or ""
        parsed = json.loads(content)
        required_keys = (
            "executive_narrative",
            "eligibility_explanation",
            "risk_explanation",
            "competitiveness_explanation",
            "recommendation_rationale",
        )
        if all(isinstance(parsed.get(k), str) and parsed[k].strip() for k in required_keys):
            enriched = dict(base_explanation)
            enriched["generation_mode"] = "llm_grounded"
            for k in required_keys:
                enriched[k] = parsed[k].strip()
            return enriched
    except Exception as exc:  # noqa: BLE001
        logger.warning("LLM explanation fallback triggered: %s", exc)
    return None


def generate_ai_explanation(
    decision: dict[str, Any],
    eligibility: dict[str, Any],
    risks: dict[str, Any],
    competitiveness: dict[str, Any],
) -> dict[str, Any]:
    """Produce grounded AI explanation and evidence citations with deterministic fallback."""
    base = _deterministic_explanation(decision, eligibility, risks, competitiveness)
    llm_enriched = _try_llm_refinement(base, decision, eligibility, risks, competitiveness)
    return llm_enriched or base
