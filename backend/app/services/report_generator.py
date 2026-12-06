"""Enterprise PDF Decision Report generator powered by ReportLab."""

from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

_BRAND_NAVY = colors.HexColor("#0F172A")
_BRAND_INDIGO = colors.HexColor("#4F46E5")
_SLATE_MUTED = colors.HexColor("#475569")
_SLATE_BORDER = colors.HexColor("#CBD5E1")
_BG_LIGHT = colors.HexColor("#F8FAFC")

_VERDICT_COLORS = {
    "BID": colors.HexColor("#059669"),
    "NO-BID": colors.HexColor("#DC2626"),
    "REVIEW_REQUIRED": colors.HexColor("#D97706"),
}


def _safe_text(value: Any, max_len: int = 320) -> str:
    """Escape XML-sensitive characters for ReportLab Paragraph and cap length."""
    text = str(value if value is not None else "-")
    if len(text) > max_len:
        text = text[: max_len - 3] + "..."
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _format_currency_value(amount: float | None, currency: str) -> str:
    """Format an optional monetary amount cleanly."""
    if amount is None:
        return "Not specified"
    return f"{currency} {amount:,.2f}".rstrip("0").rstrip(".")


def build_decision_report_pdf_bytes(full_analysis: dict[str, Any]) -> bytes:
    """Render a complete TenderLens Decision Intelligence Report as PDF bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"TenderLens Decision Report - {full_analysis['decision']['tender_title']}",
        author="TenderLens Decision Intelligence Platform",
    )

    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "TLTitle",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=_BRAND_NAVY,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "TLSubtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            textColor=_SLATE_MUTED,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "TLH2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=_BRAND_NAVY,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "TLBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=5,
        ),
        "cell": ParagraphStyle(
            "TLCell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=11,
            textColor=colors.HexColor("#1E293B"),
        ),
        "cell_bold": ParagraphStyle(
            "TLCellBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            leading=11,
            textColor=_BRAND_NAVY,
        ),
    }

    decision = full_analysis["decision"]
    eligibility = full_analysis["eligibility"]
    risks = full_analysis["risks"]
    competitiveness = full_analysis["competitiveness"]
    explanation = full_analysis["explanation"]

    verdict = decision["recommendation"]
    verdict_color = _VERDICT_COLORS.get(verdict, _BRAND_INDIGO)
    evaluated_str = str(decision.get("evaluated_at", ""))[:19].replace("T", " ")

    story: list[Any] = []

    # Header
    story.append(Paragraph("TENDERLENS · AI BID DECISION REPORT", styles["title"]))
    story.append(
        Paragraph(
            f"Tender: <b>{_safe_text(decision['tender_title'])}</b> &nbsp;|&nbsp; "
            f"Company: <b>{_safe_text(decision['company_name'])}</b> &nbsp;|&nbsp; "
            f"Generated: {_safe_text(evaluated_str)} UTC",
            styles["subtitle"],
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.5, color=_BRAND_INDIGO, spaceAfter=10))

    # Executive Verdict Scorecard
    kpi_data = [
        [
            Paragraph("<b>RECOMMENDATION</b>", styles["cell_bold"]),
            Paragraph("<b>CONFIDENCE</b>", styles["cell_bold"]),
            Paragraph("<b>ELIGIBILITY</b>", styles["cell_bold"]),
            Paragraph("<b>RISK EXPOSURE</b>", styles["cell_bold"]),
            Paragraph("<b>COMPETITIVENESS</b>", styles["cell_bold"]),
        ],
        [
            Paragraph(f"<b>{verdict.replace('_', ' ')}</b>", ParagraphStyle("Verdict", parent=styles["cell_bold"], textColor=verdict_color, fontSize=11)),
            Paragraph(f"{decision['confidence_score']}%", styles["cell_bold"]),
            Paragraph(f"{eligibility['eligibility_status']} ({eligibility['eligibility_score']}/100)", styles["cell"]),
            Paragraph(f"{risks['overall_risk_level'].upper()} ({risks['overall_risk_score']}/100)", styles["cell"]),
            Paragraph(f"{competitiveness['competitiveness_score']}/100 (Win: {competitiveness['win_probability_pct']}%)", styles["cell"]),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[38 * mm, 26 * mm, 38 * mm, 38 * mm, 38 * mm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _BG_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, _SLATE_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, _SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 8))

    # Executive Summary & AI Rationale
    story.append(Paragraph("1. Executive Decision Rationale", styles["h2"]))
    story.append(Paragraph(_safe_text(explanation["executive_narrative"], 900), styles["body"]))
    story.append(Paragraph(f"<b>AI Rationale:</b> {_safe_text(explanation['recommendation_rationale'], 900)}", styles["body"]))

    if decision.get("key_reasons"):
        for reason in decision["key_reasons"]:
            story.append(Paragraph(f"&bull; {_safe_text(reason, 300)}", styles["body"]))

    if decision.get("conditions_to_win"):
        story.append(Paragraph("<b>Recommended Actions / Conditions to Win:</b>", styles["body"]))
        for action in decision["conditions_to_win"]:
            story.append(Paragraph(f"&rarr; {_safe_text(action, 300)}", styles["body"]))

    # Section 2: Eligibility Compliance Matrix
    story.append(Paragraph("2. Eligibility Assessment Matrix", styles["h2"]))
    story.append(Paragraph(_safe_text(explanation["eligibility_explanation"], 700), styles["body"]))
    assessments = eligibility.get("requirement_assessments", [])
    if assessments:
        elig_rows = [
            [
                Paragraph("<b>Requirement</b>", styles["cell_bold"]),
                Paragraph("<b>Category</b>", styles["cell_bold"]),
                Paragraph("<b>Status</b>", styles["cell_bold"]),
                Paragraph("<b>Company Evidence / Gap</b>", styles["cell_bold"]),
            ]
        ]
        for item in assessments[:25]:
            ev_text = item.get("company_evidence") or (
                "; ".join(item.get("missing_evidence", [])) or item.get("explanation", "")
            )
            elig_rows.append(
                [
                    Paragraph(_safe_text(item["title"], 120), styles["cell"]),
                    Paragraph(_safe_text(f"{item['category']} ({'M' if item['mandatory'] else 'O'})", 40), styles["cell"]),
                    Paragraph(f"<b>{item['status']}</b>", styles["cell_bold"]),
                    Paragraph(_safe_text(ev_text, 180), styles["cell"]),
                ]
            )
        elig_table = Table(elig_rows, colWidths=[56 * mm, 26 * mm, 20 * mm, 76 * mm], repeatRows=1)
        elig_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _BRAND_NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _BG_LIGHT]),
                    ("BOX", (0, 0), (-1, -1), 0.6, _SLATE_BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, _SLATE_BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        # Override header paragraph text color cleanly via white style
        for col_idx in range(4):
            elig_rows[0][col_idx] = Paragraph(
                elig_rows[0][col_idx].text,
                ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white),
            )
        story.append(elig_table)
    else:
        story.append(Paragraph("No extracted requirements were available for evaluation.", styles["body"]))

    # Section 3: Risk Register
    story.append(Paragraph("3. Risk Register & Mitigations", styles["h2"]))
    story.append(Paragraph(_safe_text(explanation["risk_explanation"], 700), styles["body"]))
    risk_items = risks.get("risk_register", [])
    if risk_items:
        risk_rows = [
            [
                Paragraph("<b>Category</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
                Paragraph("<b>Risk Factor</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
                Paragraph("<b>Severity</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
                Paragraph("<b>Mitigation Strategy</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
            ]
        ]
        for risk in risk_items[:15]:
            risk_rows.append(
                [
                    Paragraph(_safe_text(risk["category"].title(), 30), styles["cell"]),
                    Paragraph(_safe_text(risk["title"], 110), styles["cell"]),
                    Paragraph(f"{risk['severity'].upper()} ({risk['risk_score']})", styles["cell_bold"]),
                    Paragraph(_safe_text(risk["mitigation"], 170), styles["cell"]),
                ]
            )
        risk_table = Table(risk_rows, colWidths=[24 * mm, 52 * mm, 28 * mm, 74 * mm], repeatRows=1)
        risk_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _BRAND_NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _BG_LIGHT]),
                    ("BOX", (0, 0), (-1, -1), 0.6, _SLATE_BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, _SLATE_BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(risk_table)

    # Section 4: Competitiveness & Pricing Intelligence
    story.append(Paragraph("4. Competitiveness & Pricing Intelligence", styles["h2"]))
    story.append(Paragraph(_safe_text(explanation["competitiveness_explanation"], 700), styles["body"]))
    pricing = competitiveness["pricing_intelligence"]
    story.append(
        Paragraph(
            f"<b>Estimated Contract Value:</b> {_format_currency_value(pricing.get('estimated_contract_value'), pricing.get('currency', 'INR'))} "
            f"&nbsp;|&nbsp; <b>Recommended Margin:</b> {pricing['recommended_margin_pct']}% "
            f"&nbsp;|&nbsp; <b>Pricing Posture:</b> {_safe_text(pricing['pricing_posture'])}",
            styles["body"],
        )
    )

    dim_rows = [
        [
            Paragraph("<b>Dimension</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
            Paragraph("<b>Weight</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
            Paragraph("<b>Score</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
            Paragraph("<b>Weighted Contribution</b>", ParagraphStyle("Hdr", parent=styles["cell_bold"], textColor=colors.white)),
        ]
    ]
    for dim in competitiveness["dimension_breakdown"]:
        dim_rows.append(
            [
                Paragraph(_safe_text(dim["label"], 60), styles["cell"]),
                Paragraph(f"{int(dim['weight'] * 100)}%", styles["cell"]),
                Paragraph(f"{dim['score']}/100", styles["cell_bold"]),
                Paragraph(f"+{dim['weighted_contribution']}", styles["cell"]),
            ]
        )
    dim_table = Table(dim_rows, colWidths=[80 * mm, 28 * mm, 30 * mm, 40 * mm], repeatRows=1)
    dim_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _BRAND_NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _BG_LIGHT]),
                ("BOX", (0, 0), (-1, -1), 0.6, _SLATE_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, _SLATE_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(dim_table)

    # Section 5: Grounded Evidence Citations
    citations = explanation.get("evidence_citations", [])
    if citations:
        story.append(Paragraph("5. Traceable Evidence Citations", styles["h2"]))
        for cit in citations[:10]:
            story.append(
                Paragraph(
                    f"&bull; <b>[{_safe_text(cit['pillar'].upper())}] {_safe_text(cit['topic'])}</b> "
                    f"({_safe_text(cit['reference'])}) — {_safe_text(cit['quote_or_metric'])} "
                    f"<i>[{_safe_text(cit['impact'])}]</i>",
                    styles["body"],
                )
            )

    doc.build(story)
    return buffer.getvalue()


def save_decision_report_pdf(full_analysis: dict[str, Any], target_path: Path) -> Path:
    """Write a generated PDF Decision Report to disk and return the file path."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_bytes = build_decision_report_pdf_bytes(full_analysis)
    target_path.write_bytes(pdf_bytes)
    return target_path
