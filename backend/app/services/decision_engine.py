"""Consolidated Bid / No-Bid Decision Intelligence Engine."""

from datetime import datetime, timezone
from typing import Any

from ..models.company import Company
from ..models.tender import Tender
from .company_twin import build_company_twin_summary
from .competitiveness_engine import analyze_competitiveness
from .eligibility_engine import assess_company_eligibility
from .risk_engine import analyze_tender_risks


def generate_bid_decision(
    company: Company,
    tender: Tender,
    *,
    eligibility_report: dict[str, Any] | None = None,
    risk_report: dict[str, Any] | None = None,
    competitiveness_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Synthesize Eligibility, Risk, Competitiveness, and Historical Performance into a Bid/No-Bid decision."""
    twin_summary = build_company_twin_summary(company)
    eligibility = eligibility_report or assess_company_eligibility(company=company, tender=tender)
    risks = risk_report or analyze_tender_risks(
        company=company, tender=tender, eligibility_report=eligibility
    )
    competitiveness = competitiveness_report or analyze_competitiveness(
        company=company, tender=tender, eligibility_report=eligibility
    )

    elig_status = eligibility["eligibility_status"]
    elig_score = float(eligibility["eligibility_score"])
    risk_score = float(risks["overall_risk_score"])
    risk_safety_score = round(100.0 - risk_score, 1)
    comp_score = float(competitiveness["competitiveness_score"])
    completeness = float(twin_summary["completeness_score"])

    # Composite Bid Index (0-100)
    composite_index = round(
        (0.40 * elig_score) + (0.35 * comp_score) + (0.25 * risk_safety_score),
        1,
    )

    # Deterministic Bid / No-Bid rule gates
    critical_risks = risks["severity_counts"]["critical"]
    high_risks = risks["severity_counts"]["high"]
    reasons: list[str] = []
    conditions_to_win: list[str] = []

    if company.is_blacklisted:
        recommendation = "NO-BID"
        confidence = 96.0
        reasons.append("Hard Disqualifier: Company Digital Twin indicates active blacklisting/debarment.")
        conditions_to_win.append("Resolve debarment status before participating in public tenders.")
    elif elig_status == "FAIL":
        recommendation = "NO-BID"
        confidence = round(min(95.0, 76.0 + eligibility["summary"]["mandatory_failed"] * 5.0), 1)
        reasons.append(
            f"Mandatory eligibility failure: {eligibility['summary']['mandatory_failed']} mandatory requirement(s) not satisfied."
        )
        for issue in eligibility["blocking_issues"][:3]:
            reasons.append(issue)
        conditions_to_win.append("Form a qualified consortium/JV partner to satisfy unmet mandatory thresholds, or skip this tender.")
    elif risk_score >= 78.0 or critical_risks >= 3:
        recommendation = "NO-BID"
        confidence = round(min(92.0, 70.0 + critical_risks * 6.0), 1)
        reasons.append(
            f"Excessive risk exposure (Overall Risk {risk_score}/100 with {critical_risks} critical risk(s))."
        )
        conditions_to_win.extend(risks["top_mitigations"][:3])
    elif elig_status == "REVIEW":
        recommendation = "REVIEW_REQUIRED"
        confidence = round(max(48.0, min(78.0, 52.0 + (completeness * 0.25))), 1)
        reasons.append(
            f"{eligibility['summary']['mandatory_review']} mandatory requirement(s) require manual verification or missing Digital Twin evidence."
        )
        if comp_score >= 60.0:
            reasons.append(
                f"Underlying competitiveness is promising ({comp_score}/100) once compliance gaps are verified."
            )
        conditions_to_win.append("Resolve all REVIEW eligibility items and upload missing certificates/records.")
        conditions_to_win.extend(risks["top_mitigations"][:2])
    elif comp_score < 45.0:
        recommendation = "NO-BID"
        confidence = round(min(88.0, 68.0 + (45.0 - comp_score) * 0.6), 1)
        reasons.append(
            f"Low competitiveness score ({comp_score}/100) indicates weak probability of winning against stronger incumbents."
        )
        conditions_to_win.extend(competitiveness["gaps"][:3] or ["Strengthen domain credentials and reference projects before bidding."])
    elif comp_score >= 62.0 and risk_score < 60.0 and elig_status == "PASS":
        recommendation = "BID"
        margin_from_threshold = (comp_score - 62.0) * 0.45 + (60.0 - risk_score) * 0.25
        confidence = round(min(95.0, max(72.0, 74.0 + margin_from_threshold)), 1)
        reasons.append(f"All {eligibility['summary']['mandatory_requirements']} mandatory eligibility criteria satisfied (PASS).")
        reasons.append(f"Strong competitiveness ({comp_score}/100; estimated win probability {competitiveness['win_probability_pct']}%).")
        reasons.append(f"Manageable risk profile ({risks['overall_risk_level'].upper()} risk, {risk_score}/100).")
        if competitiveness["strengths"]:
            conditions_to_win.append(f"Leverage key strengths in proposal narrative: {', '.join(competitiveness['strengths'][:2])}.")
        if risks["top_mitigations"]:
            conditions_to_win.append(risks["top_mitigations"][0])
    else:
        recommendation = "REVIEW_REQUIRED"
        confidence = round(max(55.0, min(80.0, composite_index)), 1)
        reasons.append(
            f"Eligibility passed ({elig_score}/100), but borderline competitiveness ({comp_score}/100) or elevated risk ({risk_score}/100) warrants executive review."
        )
        if high_risks > 0:
            reasons.append(f"{high_risks} high-severity risk(s) require commercial/legal mitigation sign-off.")
        conditions_to_win.extend(risks["top_mitigations"][:2])
        conditions_to_win.extend(competitiveness["gaps"][:2])

    # Historical learning & calibration summary
    outcomes = company.past_tender_outcomes or []
    won_margins = [float(o.margin_pct) for o in outcomes if o.outcome == "won" and o.margin_pct is not None]
    avg_won_margin = round(sum(won_margins) / len(won_margins), 1) if won_margins else None
    historical_calibration = {
        "past_tenders_analyzed": twin_summary["total_past_tenders"],
        "historical_win_rate_pct": twin_summary["win_rate_pct"],
        "avg_winning_margin_pct": avg_won_margin,
        "calibration_note": (
            f"Win probability calibrated against {twin_summary['total_past_tenders']} historical bid(s) "
            f"({twin_summary['win_rate_pct']}% historical win rate)."
            if twin_summary["total_past_tenders"] > 0
            else "No historical tender outcomes recorded yet; using baseline capability priors."
        ),
    }

    decision_factors = [
        {
            "factor": "Eligibility Compliance",
            "weight": 0.40,
            "score": elig_score,
            "weighted_contribution": round(elig_score * 0.40, 1),
            "status": elig_status,
        },
        {
            "factor": "Bid Competitiveness",
            "weight": 0.35,
            "score": comp_score,
            "weighted_contribution": round(comp_score * 0.35, 1),
            "status": competitiveness["competitive_tier"],
        },
        {
            "factor": "Risk Safety Index (100 - Risk)",
            "weight": 0.25,
            "score": risk_safety_score,
            "weighted_contribution": round(risk_safety_score * 0.25, 1),
            "status": f"{risks['overall_risk_level'].upper()} RISK",
        },
    ]

    return {
        "tender_id": tender.id,
        "tender_title": tender.title,
        "company_id": company.id,
        "company_name": company.name,
        "recommendation": recommendation,
        "confidence_score": confidence,
        "composite_bid_index": composite_index,
        "eligibility_status": elig_status,
        "eligibility_score": elig_score,
        "overall_risk_score": risk_score,
        "overall_risk_level": risks["overall_risk_level"],
        "competitiveness_score": comp_score,
        "win_probability_pct": competitiveness["win_probability_pct"],
        "decision_factors": decision_factors,
        "key_reasons": reasons,
        "conditions_to_win": conditions_to_win,
        "historical_calibration": historical_calibration,
        "evaluated_at": datetime.now(timezone.utc),
    }
