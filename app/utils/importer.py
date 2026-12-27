import csv
import io

from app import db
from app.models import Asset, Category, Location, STATUSES
from app.utils.codes import generate_unique_code
from app.utils.export import csv_unescape


STATUS_LABEL_TO_KEY = {label.lower(): key for key, label in STATUSES}


def resolve_or_create_category(name):
    if not name:
        return None
    category = Category.query.filter_by(name=name).first()
    if not category:
        category = Category(name=name)
        db.session.add(category)
        db.session.flush()
    return category


def resolve_or_create_location(name):
    if not name:
        return None
    location = Location.query.filter_by(name=name).first()
    if not location:
        location = Location(name=name)
        db.session.add(location)
        db.session.flush()
    return location


def import_assets_csv(file_content):
    reader = csv.reader(io.StringIO(file_content))
    header = next(reader, None)
    if not header:
        return {"created": 0, "skipped": []}

    created = 0
    skipped = []

    for line_num, row in enumerate(reader, start=2):
        if len(row) < 4:
            skipped.append({"line": line_num, "reason": "Faltan columnas requeridas"})
            continue

        row = [csv_unescape(cell.strip()) for cell in row]
        codigo_msp = row[1] if len(row) > 1 else ""
        codigo_nacional = row[2] if len(row) > 2 else ""
        description = row[3] if len(row) > 3 else ""
        color = row[4] if len(row) > 4 else ""
        category_name = row[5] if len(row) > 5 else ""
        location_name = row[6] if len(row) > 6 else ""
        status_label = row[7] if len(row) > 7 else "activo"

        if not description:
            skipped.append({"line": line_num, "reason": "Descripcion vacia"})
            continue

        status_key = STATUS_LABEL_TO_KEY.get(status_label.lower(), "activo")

        category = resolve_or_create_category(category_name)
        location = resolve_or_create_location(location_name)

        asset = Asset(
            codigo_interno=generate_unique_code(),
            codigo_msp=codigo_msp or None,
            codigo_nacional=codigo_nacional or None,
            description=description,
            color=color or None,
            status=status_key,
            category_id=category.id if category else None,
            location_id=location.id if location else None,
        )
        db.session.add(asset)
        created += 1

    if created > 0:
        db.session.commit()

    return {"created": created, "skipped": skipped}
