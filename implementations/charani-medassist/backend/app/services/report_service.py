import json
import io
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from app.models.report import HealthReport
from app.models.user import User
from app.models.medical import MedicalRecord
from app.models.risk import RiskAssessment


def generate_report(db: Session, patient_id: int) -> HealthReport:
    patient = db.query(User).filter(User.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    records = db.query(MedicalRecord).filter(MedicalRecord.patient_id == patient_id).all()
    risk_assessments = db.query(RiskAssessment).filter(
        RiskAssessment.patient_id == patient_id
    ).order_by(RiskAssessment.created_at.desc()).limit(5).all()

    latest_risk = risk_assessments[0] if risk_assessments else None

    snapshot = {
        "patient": {
            "id": patient.id,
            "name": patient.full_name,
            "email": patient.email,
            "dob": patient.date_of_birth,
            "gender": patient.gender,
        },
        "medical_records_count": len(records),
        "latest_diagnosis": records[0].diagnosis if records else None,
        "latest_risk_severity": latest_risk.severity if latest_risk else None,
        "latest_risk_score": latest_risk.risk_score if latest_risk else None,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    summary = (
        f"Patient {patient.full_name} has {len(records)} medical record(s). "
        + (f"Latest risk assessment: {latest_risk.severity.upper()} (score {latest_risk.risk_score:.1f})." if latest_risk else "No risk assessments on file.")
    )

    pdf_bytes = _build_pdf(patient, records, risk_assessments, snapshot)

    report = HealthReport(
        patient_id=patient_id,
        title=f"Health Report — {patient.full_name} — {datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
        summary=summary,
        report_data=json.dumps(snapshot),
        pdf_data=pdf_bytes,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _build_pdf(patient: User, records: list, risk_assessments: list, snapshot: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#1e3a5f")
    teal = colors.HexColor("#0d9488")

    title_style = ParagraphStyle("Title", parent=styles["Heading1"], textColor=navy, fontSize=20, spaceAfter=6)
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], textColor=teal, fontSize=13, spaceBefore=12, spaceAfter=4)
    normal_style = styles["Normal"]
    small_style = ParagraphStyle("Small", parent=styles["Normal"], fontSize=9, textColor=colors.grey)

    story = []
    story.append(Paragraph("MedAssist AI — Health Report", title_style))
    story.append(Paragraph(f"Generated: {snapshot['generated_at']}", small_style))
    story.append(HRFlowable(width="100%", thickness=1, color=teal))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Patient Information", heading_style))
    patient_data = [
        ["Full Name", patient.full_name],
        ["Email", patient.email],
        ["Date of Birth", patient.date_of_birth or "Not provided"],
        ["Gender", patient.gender or "Not provided"],
    ]
    t = Table(patient_data, colWidths=[5*cm, 12*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f9ff")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.4*cm))

    story.append(Paragraph("Medical Records Summary", heading_style))
    story.append(Paragraph(f"Total records on file: {len(records)}", normal_style))
    if records:
        rec_data = [["Date", "Diagnosis", "Doctor", "Type"]]
        for r in records[:10]:
            rec_data.append([r.visit_date or "N/A", r.diagnosis[:40], r.doctor_name or "N/A", r.record_type or "general"])
        t2 = Table(rec_data, colWidths=[3*cm, 7*cm, 4*cm, 3*cm])
        t2.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("ROWBACKGROUNDS", (1, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(t2)
    story.append(Spacer(1, 0.4*cm))

    story.append(Paragraph("Recent Risk Assessments", heading_style))
    if risk_assessments:
        ra_data = [["Date", "Risk Score", "Severity", "Emergency"]]
        for ra in risk_assessments:
            ra_data.append([
                ra.created_at.strftime("%Y-%m-%d") if ra.created_at else "N/A",
                f"{ra.risk_score:.1f}",
                ra.severity.upper(),
                "YES" if ra.is_emergency else "No",
            ])
        t3 = Table(ra_data, colWidths=[4*cm, 3*cm, 4*cm, 3*cm])
        t3.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("ROWBACKGROUNDS", (1, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(t3)
    else:
        story.append(Paragraph("No risk assessments recorded.", normal_style))

    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph(
        "DISCLAIMER: This report is generated by MedAssist AI for informational purposes only. "
        "It is not a substitute for professional medical advice, diagnosis, or treatment.",
        small_style,
    ))

    doc.build(story)
    return buffer.getvalue()


def get_reports(db: Session, patient_id: int, skip: int = 0, limit: int = 20):
    return (
        db.query(HealthReport)
        .filter(HealthReport.patient_id == patient_id)
        .order_by(HealthReport.generated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_report(db: Session, report_id: int, patient_id: int) -> HealthReport:
    r = db.query(HealthReport).filter(
        HealthReport.id == report_id,
        HealthReport.patient_id == patient_id,
    ).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    return r
