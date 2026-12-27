import csv
import io

from app.utils import format_local_time
from app.utils.export import build_table_pdf, csv_escape, text_cell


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
            writer.writerow(map(csv_escape, [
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
            ]))
    return output.getvalue()


def export_inspections_pdf(inspections):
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
                (item.asset.codigo_msp if item.asset else None) or "-",
                (item.asset.codigo_nacional if item.asset else None) or "-",
                text_cell(item.asset.description if item.asset else None),
                item.asset.location.name if item.asset and item.asset.location else "Sin ubicacion",
                "Si" if item.location_verified else "No",
                item.location_found.name if item.location_found else "-",
                text_cell(item.notes),
            ])

    return build_table_pdf("Historial de Inspecciones", data, col_widths, centered_cols=(0,))
