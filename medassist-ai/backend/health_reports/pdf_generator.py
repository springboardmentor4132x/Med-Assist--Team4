"""PDF generator for Module 6 Health Reports using ReportLab."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import HealthReport
from .service import OFFICIAL_DISCLAIMER


def _fmt_label(text: str) -> str:
    return str(text).replace("_", " ").strip().capitalize()


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def build_report_pdf(report: HealthReport) -> bytes:
    """Render a HealthReport snapshot into a structured, readable PDF byte buffer."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"MedAssist AI Health Report - {report.report_id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MedTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0f4c81"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "MedSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        "MedSection",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#0f4c81"),
        spaceBefore=12,
        spaceAfter=6,
    )
    subhead_style = ParagraphStyle(
        "MedSubHead",
        parent=styles["Heading3"],
        fontSize=10.5,
        textColor=colors.HexColor("#1f2937"),
        spaceBefore=6,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "MedBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#111827"),
        spaceAfter=4,
    )
    muted_style = ParagraphStyle(
        "MedMuted",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=6,
    )
    alert_style = ParagraphStyle(
        "MedAlert",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#991b1b"),
        spaceAfter=6,
    )

    snap = report.report_snapshot or {}
    patient = snap.get("patient_info") or {}
    symptoms = snap.get("symptom_analysis") or {}
    prediction = snap.get("disease_prediction") or {}
    risk = snap.get("risk_assessment") or {}
    recs = snap.get("treatment_recommendations") or {}
    disclaimer = snap.get("disclaimer") or OFFICIAL_DISCLAIMER

    generated_str = report.created_at.strftime("%Y-%m-%d %H:%M UTC") if report.created_at else "N/A"

    story = []
    story.append(_p("MedAssist AI — Preliminary Health Report", title_style))
    story.append(
        _p(
            f"Report ID: {report.report_id}   |   Generated: {generated_str}",
            subtitle_style,
        )
    )

    # Section A: Patient Information
    story.append(_p("A. Patient Information", section_style))
    patient_rows = [
        [_p("Patient Name", body_style), _p(patient.get("full_name", "N/A"), body_style)],
        [_p("Age / Gender", body_style), _p(f"{patient.get('age', 'N/A')} yrs / {_fmt_label(patient.get('gender', 'N/A'))}", body_style)],
        [_p("Blood Group", body_style), _p(patient.get("blood_group") or "Not specified", body_style)],
        [_p("Symptom Assessment Ref", body_style), _p(f"#{report.symptom_assessment_id}", body_style)],
        [_p("Risk Assessment Ref", body_style), _p(report.risk_assessment_id, body_style)],
    ]
    active_hist = patient.get("active_medical_history") or []
    hist_summary = (
        ", ".join(f"{h.get('title')} ({h.get('status')})" for h in active_hist)
        if active_hist
        else "None recorded on file"
    )
    patient_rows.append([_p("Active Medical History", body_style), _p(hist_summary, body_style)])

    t_patient = Table(patient_rows, colWidths=[52 * mm, 122 * mm])
    t_patient.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3f4f6")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t_patient)

    # Section B: Symptom Analysis (Module 2)
    story.append(_p("B. Symptom Analysis (Module 2)", section_style))
    sym_list = symptoms.get("selected_symptoms") or []
    if sym_list:
        formatted_syms = ", ".join(_fmt_label(s) for s in sym_list)
        story.append(_p(f"Reported Symptoms ({len(sym_list)}): {formatted_syms}", body_style))
    else:
        story.append(_p("No individual symptom names were recorded in this snapshot.", muted_style))

    # Section C: Disease Prediction (Module 3)
    story.append(_p("C. Disease Prediction (Module 3)", section_style))
    pred_items = prediction.get("predictions") or []
    if prediction.get("prediction_status") == "available" and pred_items:
        pred_rows = [[_p("Rank", body_style), _p("Disease Pattern", body_style), _p("Model Output", body_style)]]
        for idx, item in enumerate(pred_items, start=1):
            label = item.get("score_label", "Score")
            val = item.get("score_value", "N/A")
            pred_rows.append([_p(str(idx), body_style), _p(item.get("disease", "Unknown"), body_style), _p(f"{label}: {val}", body_style)])

        t_pred = Table(pred_rows, colWidths=[18 * mm, 92 * mm, 64 * mm])
        t_pred.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bae6fd")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(t_pred)
        story.append(Spacer(1, 4))
    else:
        reason = prediction.get("unavailable_reason") or "Disease prediction results were unavailable for this assessment."
        story.append(_p(reason, body_style))

    story.append(_p(prediction.get("limitation_note") or "", muted_style))

    # Section D: Risk Assessment (Module 4)
    story.append(_p("D. Risk Assessment (Module 4)", section_style))
    if risk.get("emergency_flag"):
        story.append(
            _p(
                "EMERGENCY WARNING: Possible emergency warning signs were detected. Seek urgent medical care immediately.",
                alert_style,
            )
        )
        for er in risk.get("emergency_reasons") or []:
            story.append(_p(f"• {er.get('label', 'Warning')}: {er.get('basis', '')}", alert_style))

    score_text = f"{risk.get('risk_score')}/100" if risk.get("risk_score") is not None else "Not calculated"
    risk_rows = [
        [_p("Risk Category", body_style), _p(str(risk.get("risk_category", "UNKNOWN")), body_style)],
        [_p("Severity Level", body_style), _p(str(risk.get("severity_level", "UNKNOWN")), body_style)],
        [_p("Risk Score", body_style), _p(score_text, body_style)],
    ]
    t_risk = Table(risk_rows, colWidths=[52 * mm, 122 * mm])
    t_risk.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3f4f6")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t_risk)
    story.append(Spacer(1, 4))

    if risk.get("explanation"):
        story.append(_p(f"Assessment Summary: {risk['explanation']}", body_style))

    for g in risk.get("guidance") or []:
        story.append(_p(f"• {g}", body_style))

    # Section E: Treatment Recommendations (Module 5)
    story.append(_p("E. Preliminary Care & Lifestyle Recommendations (Module 5)", section_style))
    if not recs.get("available"):
        story.append(
            _p(
                recs.get("unavailable_reason")
                or "No Module 5 recommendations were stored for this assessment.",
                muted_style,
            )
        )
    else:
        if recs.get("uncertainty_note"):
            story.append(_p(recs["uncertainty_note"], muted_style))

        categories = [
            ("Healthcare Recommendations", recs.get("healthcare_recommendations") or []),
            ("Preventive Care Suggestions", recs.get("preventive_care") or []),
            ("Lifestyle Advice", recs.get("lifestyle_advice") or []),
            ("Follow-up Guidance", recs.get("follow_up_guidance") or []),
        ]
        for cat_title, items in categories:
            story.append(_p(cat_title, subhead_style))
            if not items:
                story.append(_p("No specific items recorded in this category.", muted_style))
            else:
                for it in items:
                    sub = f"[{_fmt_label(it['sub_category'])}] " if it.get("sub_category") else ""
                    src = f" (Source: {it['source']})" if it.get("source") else ""
                    story.append(_p(f"• {sub}{it.get('text', '')}{src}", body_style))

    # Section F: Medical Disclaimer
    story.append(_p("F. Medical Disclaimer", section_style))
    story.append(_p(disclaimer, muted_style))

    doc.build(story)
    return buf.getvalue()