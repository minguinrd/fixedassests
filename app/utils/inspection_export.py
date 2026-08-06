import csv
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, legal
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.utils import format_local_time

PAGE_WIDTH = landscape(legal)[0]  # 1008pt
MARGIN = 18  # 0.25 inch
USABLE_WIDTH = PAGE_WIDTH - (MARGIN * 2)  # 972pt


def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(MARGIN, 20, f"Generado: {format_local_time(datetime.utcnow())}")
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 20, f"Pagina {doc.page}")
    canvas.restoreState()


def _build_doc(buffer, title, data, col_widths):
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(legal),
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
    )
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(title, styles["Title"]))
    elements.append(Spacer(1, 12))

    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("TOPPADDING", (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
    ]))

    elements.append(table)
    doc.build(elements, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return buffer.getvalue()


def export_inspections_csv(inspections):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Fecha Inspeccion",
        "Estado Inspeccion",
        "Codigo Interno",
        "Codigo MSP",
        "Codigo Nacional",
        "Descripcion Activo",
        "Ubicacion Registrada",
        "En Ubicacion",
        "Ubicacion Encontrada",
        "Notas Item",
    ])
    for ins in inspections:
        for item in ins.items:
            writer.writerow([
                format_local_time(ins.inspection_date) if ins.inspection_date else "",
                ins.get_status_label(),
                item.asset.codigo_interno if item.asset else "",
                item.asset.codigo_msp if item.asset else "",
                item.asset.codigo_nacional if item.asset else "",
                item.asset.description if item.asset else "",
                item.asset.location.name if item.asset and item.asset.location else "",
                "Si" if item.location_verified else "No",
                item.location_found.name if item.location_found else "",
                item.notes or "",
            ])
    return output.getvalue()


def export_inspections_pdf(inspections):
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()

    col_widths = [90, 65, 85, 75, 80, 155, 110, 45, 115, 140]

    data = [
        [
            "Fecha",
            "Estado",
            "Codigo",
            "MSP",
            "Nac.",
            "Descripcion",
            "Ubic. Reg.",
            "En Ubic.",
            "Ubic. Encontrada",
            "Notas",
        ]
    ]
    for ins in inspections:
        for item in ins.items:
            data.append([
                format_local_time(ins.inspection_date) if ins.inspection_date else "-",
                ins.get_status_label(),
                item.asset.codigo_interno if item.asset else "-",
                item.asset.codigo_msp if item.asset else "-",
                item.asset.codigo_nacional if item.asset else "-",
                Paragraph(item.asset.description if item.asset else "-", styles["Normal"]),
                item.asset.location.name if item.asset and item.asset.location else "Sin ubicacion",
                "Si" if item.location_verified else "No",
                item.location_found.name if item.location_found else "-",
                Paragraph(item.notes or "-", styles["Normal"]),
            ])

    return _build_doc(buffer, "Historial de Inspecciones", data, col_widths)
