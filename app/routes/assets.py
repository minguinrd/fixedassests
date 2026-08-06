import csv
import io

from flask import Blueprint, abort, flash, make_response, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Asset, AssetMovement, AuditLog, Category, Location, STATUSES, STATUS_MAP
from app.utils.barcode import generate_barcode_image, generate_label_image
from app.utils.codes import generate_unique_code
from app.utils.decorators import admin_required
from app.utils import format_local_time
from app.utils.export import export_assets_csv, export_assets_pdf, export_movements_csv, export_movements_pdf
from app.utils.importer import import_assets_csv

assets_bp = Blueprint("assets", __name__)


def _log_audit(action, resource, resource_id=None, details=None):
    log = AuditLog(
        user_id=current_user.id if current_user.is_authenticated else None,
        action=action,
        resource=resource,
        resource_id=resource_id,
        details=details,
        ip_address=request.remote_addr,
    )
    db.session.add(log)
    db.session.commit()


@assets_bp.route("/")
@login_required
def list_assets():
    query = Asset.query

    search = request.args.get("search", "").strip()
    category_id = request.args.get("category_id", "")
    location_id = request.args.get("location_id", "")
    status = request.args.get("status", "")
    group_by = request.args.get("group_by", "location")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 25, type=int)

    if search:
        query = query.filter(
            db.or_(
                Asset.codigo_interno.contains(search),
                Asset.codigo_msp.contains(search),
                Asset.codigo_nacional.contains(search),
                Asset.description.contains(search),
            )
        )
    if category_id:
        query = query.filter_by(category_id=int(category_id))
    if location_id:
        query = query.filter_by(location_id=int(location_id))
    if status:
        query = query.filter_by(status=status)

    if group_by == "location":
        assets = query.order_by(Asset.location_id, Asset.codigo_interno).all()
        grouped_assets = {}
        for asset in assets:
            loc_name = asset.location.name if asset.location else "Sin ubicacion"
            if loc_name not in grouped_assets:
                grouped_assets[loc_name] = []
            grouped_assets[loc_name].append(asset)
        grouped_assets = dict(sorted(grouped_assets.items()))
        pagination = None
    else:
        pagination = query.order_by(Asset.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
        grouped_assets = None

    categories = Category.query.order_by(Category.name).all()
    locations = Location.query.order_by(Location.name).all()

    return render_template(
        "assets/list.html",
        assets=pagination.items if pagination else [],
        pagination=pagination,
        grouped_assets=grouped_assets,
        group_by=group_by,
        categories=categories,
        locations=locations,
        statuses=STATUSES,
        search=search,
        selected_category=category_id,
        selected_location=location_id,
        selected_status=status,
        per_page=per_page,
    )


@assets_bp.route("/create", methods=["GET", "POST"])
@login_required
def create_asset():
    if request.method == "POST":
        codigo_interno = generate_unique_code()
        asset = Asset(
            codigo_interno=codigo_interno,
            codigo_msp=request.form.get("codigo_msp", "").strip() or None,
            codigo_nacional=request.form.get("codigo_nacional", "").strip() or None,
            description=request.form.get("description", "").strip(),
            color=request.form.get("color", "").strip(),
            status=request.form.get("status", "activo"),
            category_id=request.form.get("category_id") or None,
            location_id=request.form.get("location_id") or None,
        )
        db.session.add(asset)
        db.session.commit()
        _log_audit("create", "asset", asset.id, f"Created asset {codigo_interno}")
        flash(f"Activo creado con codigo: {codigo_interno}", "success")
        return redirect(url_for("assets.view_asset", asset_id=asset.id))

    categories = Category.query.order_by(Category.name).all()
    locations = Location.query.order_by(Location.name).all()
    return render_template("assets/form.html", asset=None, categories=categories, locations=locations, statuses=STATUSES)


@assets_bp.route("/<int:asset_id>")
@login_required
def view_asset(asset_id):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        abort(404)
    return render_template("assets/detail.html", asset=asset)


@assets_bp.route("/<int:asset_id>/edit", methods=["GET", "POST"])
@login_required
def edit_asset(asset_id):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        abort(404)

    if request.method == "POST":
        old_location_id = asset.location_id
        new_location_id = request.form.get("location_id")
        new_location_id = int(new_location_id) if new_location_id else None

        asset.codigo_msp = request.form.get("codigo_msp", "").strip() or None
        asset.codigo_nacional = request.form.get("codigo_nacional", "").strip() or None
        asset.description = request.form.get("description", "").strip()
        asset.color = request.form.get("color", "").strip()
        asset.status = request.form.get("status", "activo")
        asset.category_id = request.form.get("category_id") or None
        asset.location_id = new_location_id

        if old_location_id != new_location_id:
            notes = request.form.get("movement_notes", "").strip() or None
            movement = AssetMovement(
                asset_id=asset.id,
                from_location_id=old_location_id,
                to_location_id=new_location_id,
                user_id=current_user.id,
                notes=notes,
            )
            db.session.add(movement)

        db.session.commit()
        _log_audit("update", "asset", asset.id, f"Updated asset {asset.codigo_interno}")
        flash("Activo actualizado correctamente.", "success")
        return redirect(url_for("assets.view_asset", asset_id=asset.id))

    categories = Category.query.order_by(Category.name).all()
    locations = Location.query.order_by(Location.name).all()
    return render_template("assets/form.html", asset=asset, categories=categories, locations=locations, statuses=STATUSES)


@assets_bp.route("/<int:asset_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_asset(asset_id):
    asset = db.session.get(Asset, asset_id)
    if asset:
        codigo = asset.codigo_interno
        db.session.delete(asset)
        db.session.commit()
        _log_audit("delete", "asset", asset_id, f"Deleted asset {codigo}")
        flash("Activo eliminado correctamente.", "success")
    return redirect(url_for("assets.list_assets"))


@assets_bp.route("/<int:asset_id>/barcode")
@login_required
def asset_barcode(asset_id):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        abort(404)

    img = generate_barcode_image(asset.codigo_interno)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    response = make_response(buf.getvalue())
    response.headers["Content-Type"] = "image/png"
    response.headers["Content-Disposition"] = f"inline; filename={asset.codigo_interno}_barcode.png"
    return response


@assets_bp.route("/<int:asset_id>/print-label")
@login_required
def print_label(asset_id):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        abort(404)

    from app.utils.helpers import get_or_create_settings
    settings = get_or_create_settings()

    img = generate_label_image(
        asset.codigo_interno,
        asset.description,
        asset.codigo_msp or "",
        asset.codigo_nacional or "",
        app_name=settings.app_name if settings else "Activos Fijos",
        logo_path=settings.logo_path if settings else None,
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    return send_file(buf, mimetype="image/png", download_name=f"{asset.codigo_interno}_label.png")


@assets_bp.route("/<int:asset_id>/label-preview")
@login_required
def label_preview(asset_id):
    asset = db.session.get(Asset, asset_id)
    if not asset:
        abort(404)

    from app.utils.helpers import get_or_create_settings
    settings = get_or_create_settings()

    img = generate_label_image(
        asset.codigo_interno,
        asset.description,
        asset.codigo_msp or "",
        asset.codigo_nacional or "",
        app_name=settings.app_name if settings else "Activos Fijos",
        logo_path=settings.logo_path if settings else None,
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    response = make_response(buf.getvalue())
    response.headers["Content-Type"] = "image/png"
    response.headers["Content-Disposition"] = "inline"
    return response


@assets_bp.route("/export/csv")
@login_required
@admin_required
def export_csv():
    assets = Asset.query.order_by(Asset.location_id, Asset.codigo_interno).all()
    csv_data = export_assets_csv(assets)
    response = make_response(csv_data)
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=activos_fijos.csv"
    return response


@assets_bp.route("/export/pdf")
@login_required
@admin_required
def export_pdf():
    assets = Asset.query.order_by(Asset.location_id, Asset.codigo_interno).all()
    pdf_data = export_assets_pdf(assets)
    response = make_response(pdf_data)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "attachment; filename=activos_fijos.pdf"
    return response


@assets_bp.route("/movements")
@login_required
def movements():
    query = AssetMovement.query

    asset_id = request.args.get("asset_id", "")
    if asset_id:
        query = query.filter_by(asset_id=int(asset_id))

    history = query.order_by(AssetMovement.moved_at.desc()).all()
    assets = Asset.query.order_by(Asset.codigo_interno).all()

    return render_template(
        "assets/movements.html",
        movements=history,
        assets=assets,
        selected_asset=asset_id,
    )


@assets_bp.route("/movements/<int:movement_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_movement(movement_id):
    movement = db.session.get(AssetMovement, movement_id)
    if movement:
        db.session.delete(movement)
        db.session.commit()
        _log_audit("delete", "movement", movement_id)
        flash("Movimiento eliminado.", "success")
    return redirect(url_for("assets.movements"))


@assets_bp.route("/movements/clear", methods=["POST"])
@login_required
@admin_required
def clear_movements():
    AssetMovement.query.delete()
    db.session.commit()
    _log_audit("clear", "movements", details="Cleared all movements")
    flash("Historial de movimientos limpiado.", "success")
    return redirect(url_for("assets.movements"))


@assets_bp.route("/movements/export/csv")
@login_required
@admin_required
def export_movements_csv_route():
    asset_id = request.args.get("asset_id", "")
    query = AssetMovement.query
    if asset_id:
        query = query.filter_by(asset_id=int(asset_id))
    movements = query.order_by(AssetMovement.to_location_id, AssetMovement.moved_at.desc()).all()

    csv_data = export_movements_csv(movements)
    response = make_response(csv_data)
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=historial_movimientos.csv"
    return response


@assets_bp.route("/movements/export/pdf")
@login_required
@admin_required
def export_movements_pdf_route():
    asset_id = request.args.get("asset_id", "")
    query = AssetMovement.query
    if asset_id:
        query = query.filter_by(asset_id=int(asset_id))
    movements = query.order_by(AssetMovement.to_location_id, AssetMovement.moved_at.desc()).all()

    pdf_data = export_movements_pdf(movements)
    response = make_response(pdf_data)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "attachment; filename=historial_movimientos.pdf"
    return response


@assets_bp.route("/import", methods=["GET", "POST"])
@login_required
@admin_required
def import_assets():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("Seleccione un archivo CSV.", "warning")
            return redirect(url_for("assets.import_assets"))

        if not file.filename.endswith(".csv"):
            flash("El archivo debe ser un CSV.", "danger")
            return redirect(url_for("assets.import_assets"))

        try:
            content = file.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            flash("Error al leer el archivo. Asegurese de que sea un CSV codificado en UTF-8.", "danger")
            return redirect(url_for("assets.import_assets"))

        result = import_assets_csv(content)

        if result["created"] > 0:
            _log_audit("import", "assets", details=f"Imported {result['created']} assets")
            flash(f"{result['created']} activo(s) importado(s) correctamente.", "success")

        if result["skipped"]:
            skipped_msgs = [f"Linea {s['line']}: {s['reason']}" for s in result["skipped"]]
            flash(f"{len(result['skipped'])} fila(s) omitida(s): " + "; ".join(skipped_msgs), "warning")

        if result["created"] == 0 and not result["skipped"]:
            flash("No se encontraron activos para importar.", "warning")

        return redirect(url_for("assets.list_assets"))

    return render_template("assets/import.html")


@assets_bp.route("/import/template")
@login_required
@admin_required
def import_template():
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
    writer.writerow([
        "",
        "12345",
        "67890",
        "Laptop Dell Latitude 5520",
        "#C0C0C0",
        "Computadoras",
        "Oficina Principal",
        "Activo",
    ])

    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=plantilla_importar_activos.csv"
    return response
