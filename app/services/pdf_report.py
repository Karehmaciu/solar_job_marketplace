from datetime import datetime, timezone
from io import BytesIO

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

BRAND_GREEN = colors.HexColor("#16a34a")
LIGHT_GREEN = colors.HexColor("#e8f5ee")
DARK = colors.HexColor("#111827")
MUTED = colors.HexColor("#6b7280")
LINE = colors.HexColor("#e5e7eb")
AMBER = colors.HexColor("#d97706")


def _label_style(styles):
    return ParagraphStyle("sc_label", parent=styles["Normal"], fontSize=8, textColor=MUTED, spaceAfter=1)


def _normal_style(styles):
    return ParagraphStyle("sc_normal", parent=styles["Normal"], fontSize=9, textColor=DARK, spaceAfter=2)


def _heading_style(styles):
    return ParagraphStyle(
        "sc_heading", parent=styles["Normal"],
        fontSize=12, textColor=BRAND_GREEN,
        fontName="Helvetica-Bold", spaceAfter=6, spaceBefore=10,
    )


def _kv_table(rows, col_widths=(50 * mm, 115 * mm)):
    t = Table(rows, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
        ("TEXTCOLOR", (1, 0), (1, -1), DARK),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [LIGHT_GREEN, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def generate_job_report(job, estimate) -> bytes:
    """Generate a PDF report for a solar job and return the raw bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"Off Grid Energy Alternative Technologies – {job.title}",
        author="Off Grid Energy Alternative Technologies",
    )

    styles = getSampleStyleSheet()
    normal = _normal_style(styles)
    label = _label_style(styles)
    heading = _heading_style(styles)
    title_style = ParagraphStyle(
        "sc_title", parent=styles["Normal"],
        fontSize=20, textColor=BRAND_GREEN, fontName="Helvetica-Bold",
        spaceAfter=8, leading=26,
    )
    subtitle_style = ParagraphStyle(
        "sc_subtitle", parent=styles["Normal"],
        fontSize=10, textColor=MUTED, spaceBefore=2, spaceAfter=6,
    )

    client = job.client
    profile = client.client_profile
    generated_at = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")

    story = []

    # ── Header ─────────────────────────────────────────────────────────────
    story.append(Paragraph("Off Grid Energy Alternative Technologies", title_style))
    story.append(Paragraph("Solar Installation Job Report", subtitle_style))
    story.append(Paragraph(f"Generated: {generated_at} &nbsp;·&nbsp; Job ID: #{job.id}", label))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_GREEN, spaceAfter=10))

    # ── Client Details ──────────────────────────────────────────────────────
    story.append(Paragraph("Client Details", heading))
    story.append(_kv_table([
        ["Full Name", client.full_name],
        ["Email", client.email],
        ["Phone", client.phone],
        ["County", profile.county if profile else "—"],
        ["Town", profile.town if profile else "—"],
        ["Neighbourhood", profile.area if profile else "—"],
    ]))

    # ── Job Details ─────────────────────────────────────────────────────────
    story.append(Paragraph("Job Details", heading))
    story.append(_kv_table([
        ["Title", job.title],
        ["Type", job.job_type],
        ["County", job.county],
        ["Town", job.town],
        ["Public Area", job.area_public],
        ["Exact Location", job.exact_location or "—"],
        ["Budget", f"KES {job.budget_kes:,}" if job.budget_kes else "Not specified"],
        ["Urgency", job.urgency],
        ["Status", job.status.value.capitalize()],
        ["Posted", job.created_at.strftime("%d %B %Y")],
    ]))

    story.append(Spacer(1, 6))
    story.append(Paragraph("Job Description", label))
    story.append(Paragraph(job.description or "—", normal))

    # ── Load Sheet ──────────────────────────────────────────────────────────
    story.append(Paragraph("Load Sheet – Appliances", heading))
    if job.load_items:
        header_row = ["Appliance", "Qty", "Watts\neach", "Hours\n/day", "Type", "Use\nperiod", "Wh/day"]
        data_rows = [
            [
                item.appliance_name,
                str(item.quantity),
                str(item.watts),
                f"{float(item.hours_per_day):.1f}",
                item.load_type,
                item.use_period,
                f"{item.daily_wh:,.0f}",
            ]
            for item in job.load_items
        ]
        total_wh = sum(item.daily_wh for item in job.load_items)
        total_row = ["TOTAL", "", "", "", "", "", f"{total_wh:,.0f}"]
        table_data = [header_row] + data_rows + [total_row]

        col_w = [52 * mm, 12 * mm, 16 * mm, 16 * mm, 14 * mm, 18 * mm, 21 * mm]
        load_table = Table(table_data, colWidths=col_w)
        load_table.setStyle(TableStyle([
            # header
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            # data rows
            ("FONTSIZE", (0, 1), (-1, -2), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, LIGHT_GREEN]),
            # total row
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#dcfce7")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, -1), (-1, -1), 9),
            # grid
            ("GRID", (0, 0), (-1, -1), 0.5, LINE),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(load_table)
    else:
        story.append(Paragraph("No appliances have been added to this job yet.", normal))

    # ── System Estimate ─────────────────────────────────────────────────────
    story.append(Paragraph("System Estimate", heading))
    story.append(_kv_table([
        ["Daily Energy Consumption", f"{estimate['daily_kwh']} kWh/day"],
        ["Total Connected Load", f"{estimate['connected_watts']} W"],
        ["Suggested Minimum Inverter", f"{estimate['inverter_watts']} W"],
        ["Estimated Battery Capacity", f"{estimate['battery_wh']} Wh  ({estimate['battery_wh'] / 1000:.1f} kWh)"],
        ["Estimated Solar Panel Array", f"{estimate['panel_watts']} W  ({estimate['panel_watts'] / 1000:.2f} kWp)"],
    ], col_widths=(80 * mm, 85 * mm)))

    if estimate.get("warnings"):
        story.append(Spacer(1, 4))
        warn_style = ParagraphStyle("warn", parent=normal, textColor=AMBER, fontSize=8)
        for w in estimate["warnings"]:
            story.append(Paragraph(f"Note: {w}", warn_style))

    # ── Footer ──────────────────────────────────────────────────────────────
    story.append(Spacer(1, 18))
    story.append(HRFlowable(width="100%", thickness=0.5, color=LINE))
    story.append(Spacer(1, 4))
    footer_style = ParagraphStyle("footer", parent=styles["Normal"], fontSize=7, textColor=MUTED)
    story.append(Paragraph(
        "CONFIDENTIAL — This report is generated by Off Grid Energy Alternative Technologies and is intended solely for "
        "qualified, licensed solar technicians who have been granted access to this job. "
        "Redistribution without authorisation is strictly prohibited.",
        footer_style,
    ))

    doc.build(story)
    return buf.getvalue()
