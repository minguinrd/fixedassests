import csv
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, legal
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import STATUS_MAP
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
        ("ALIGN", (4, 1), (4, -1), "CENTER"),
        ("ALIGN", (7, 1), (7, -1), "CENTER"),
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


def export_assets_csv(assets):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Codigo Interno",
        "Codigo MSP",
        "Codigo Nacional",
        "Descripcion",
        "Color",
        "Categoria",
        "Ubicacion",
        "Estado",
    ])
    for asset in assets:
        writer.writerow([
            asset.codigo_interno,
            asset.codigo_msp or "",
            asset.codigo_nacional or "",
            asset.description,
            asset.color or "",
            asset.category.name if asset.category else "",
            asset.location.name if asset.location else "",
            asset.get_status_label(),
        ])
    return output.getvalue()


def export_assets_pdf(assets):
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()

    col_widths = [110, 80, 80, 290, 55, 120, 120, 135]

    data = [
        [
            "Codigo",
            "MSP",
            "Nac.",
            "Descripcion",
            "Color",
            "Categoria",
            "Ubicacion",
            "Estado",
        ]
    ]
    for asset in assets:
        data.append([
            asset.codigo_interno,
            asset.codigo_msp or "-",
            asset.codigo_nacional or "-",
            Paragraph(asset.description, styles["Normal"]),
            asset.color or "-",
            asset.category.name if asset.category else "-",
            asset.location.name if asset.location else "-",
            asset.get_status_label(),
        ])

    return _build_doc(buffer, "Inventario de Activos Fijos", data, col_widths)


def export_movements_csv(movements):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Fecha", "Codigo Interno", "Codigo MSP", "Codigo Nacional", "Origen", "Destino", "Movido por", "Notas"])
    for m in movements:
        writer.writerow([
            format_local_time(m.moved_at) if m.moved_at else "",
            m.asset.codigo_interno if m.asset else "",
            m.asset.codigo_msp if m.asset else "",
            m.asset.codigo_nacional if m.asset else "",
            m.from_location.name if m.from_location else "Sin ubicacion",
            m.to_location.name if m.to_location else "Sin ubicacion",
            m.user.full_name if m.user else "",
            m.notes or "",
        ])
    return output.getvalue()


def export_movements_pdf(movements):
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()

    col_widths = [100, 85, 75, 80, 130, 130, 110, 262]

    data = [
        [
            "Fecha",
            "Codigo",
            "MSP",
            "Nac.",
            "Origen",
            "Destino",
            "Movido por",
            "Notas",
        ]
    ]
    for m in movements:
        data.append([
            format_local_time(m.moved_at) if m.moved_at else "-",
            m.asset.codigo_interno if m.asset else "-",
            m.asset.codigo_msp if m.asset else "-",
            m.asset.codigo_nacional if m.asset else "-",
            m.from_location.name if m.from_location else "Sin ubicacion",
            m.to_location.name if m.to_location else "Sin ubicacion",
            m.user.full_name if m.user else "-",
            Paragraph(m.notes or "-", styles["Normal"]),
        ])

    return _build_doc(buffer, "Historial de Movimientos", data, col_widths)
