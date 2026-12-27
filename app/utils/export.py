import csv
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from flask import make_response
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, legal
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.utils import format_local_time

PAGE_WIDTH = landscape(legal)[0]  # 1008pt
MARGIN = 18  # 0.25 inch


def csv_response(data, filename):
    return _download(data, "text/csv; charset=utf-8", filename)


def pdf_response(data, filename):
    return _download(data, "application/pdf", filename)


def _download(data, content_type, filename):
    response = make_response(data)
    response.headers["Content-Type"] = content_type
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response


# Spreadsheets run cells starting with these as formulas; a leading quote makes them plain text.
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def csv_escape(value):
    return f"'{value}" if value and value.startswith(FORMULA_PREFIXES) else value


def csv_unescape(value):
    return value[1:] if value.startswith("'") and value[1:].startswith(FORMULA_PREFIXES) else value


def text_cell(text):
    # Paragraph parses its input as markup, so user text must be escaped.
    return Paragraph(escape(text or "-"), getSampleStyleSheet()["Normal"])


def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(MARGIN, 20, f"Generado: {format_local_time(datetime.now(timezone.utc))}")
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 20, f"Pagina {doc.page}")
    canvas.restoreState()


def build_table_pdf(title, data, col_widths, centered_cols=(0, 4, 7)):
    buffer = io.BytesIO()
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
        *[("ALIGN", (col, 1), (col, -1), "CENTER") for col in centered_cols],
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
        writer.writerow(map(csv_escape, [
            asset.codigo_interno,
            asset.codigo_msp or "",
            asset.codigo_nacional or "",
            asset.description,
            asset.color or "",
            asset.category.name if asset.category else "",
            asset.location.name if asset.location else "",
            asset.get_status_label(),
        ]))
    return output.getvalue()


def export_assets_pdf(assets, title="Inventario de Activos Fijos"):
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
            text_cell(asset.description),
            asset.color or "-",
            asset.category.name if asset.category else "-",
            asset.location.name if asset.location else "-",
            asset.get_status_label(),
        ])

    return build_table_pdf(title, data, col_widths)


def export_movements_csv(movements):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Fecha", "Codigo Interno", "Codigo MSP", "Codigo Nacional", "Origen", "Destino", "Movido por", "Notas"])
    for m in movements:
        writer.writerow(map(csv_escape, [
            format_local_time(m.moved_at) if m.moved_at else "",
            m.asset.codigo_interno if m.asset else "",
            m.asset.codigo_msp if m.asset else "",
            m.asset.codigo_nacional if m.asset else "",
            m.from_location.name if m.from_location else "Sin ubicacion",
            m.to_location.name if m.to_location else "Sin ubicacion",
            m.user.full_name if m.user else "",
            m.notes or "",
        ]))
    return output.getvalue()


def export_movements_pdf(movements):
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
            (m.asset.codigo_msp if m.asset else None) or "-",
            (m.asset.codigo_nacional if m.asset else None) or "-",
            m.from_location.name if m.from_location else "Sin ubicacion",
            m.to_location.name if m.to_location else "Sin ubicacion",
            m.user.full_name if m.user else "-",
            text_cell(m.notes),
        ])

    return build_table_pdf("Historial de Movimientos", data, col_widths)
