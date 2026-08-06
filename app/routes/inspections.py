from flask import Blueprint, abort, flash, make_response, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Asset, Inspection, InspectionItem, INSPECTION_STATUSES, Location
from app.utils.decorators import admin_required
from app.utils.inspection_export import export_inspections_csv, export_inspections_pdf

inspections_bp = Blueprint("inspections", __name__)


@inspections_bp.route("/inspections")
@login_required
@admin_required
def list_inspections():
    status = request.args.get("status", "").strip()

    query = Inspection.query
    if status:
        query = query.filter_by(status=status)

    inspections = query.order_by(Inspection.inspection_date.desc()).all()

    return render_template(
        "inspections/list.html",
        inspections=inspections,
        statuses=INSPECTION_STATUSES,
        selected_status=status,
    )


@inspections_bp.route("/inspections/create", methods=["POST"])
@login_required
@admin_required
def create_inspection():
    inspection = Inspection(
        user_id=current_user.id,
        status="pendiente",
    )
    db.session.add(inspection)
    db.session.flush()

    assets = Asset.query.order_by(Asset.codigo_interno).all()
    for asset in assets:
        item = InspectionItem(
            inspection_id=inspection.id,
            asset_id=asset.id,
            location_verified=False,
        )
        db.session.add(item)

    db.session.commit()
    flash("Nueva inspeccion creada. Complete el checklist a continuacion.", "success")
    return redirect(url_for("inspections.checklist", id=inspection.id))


@inspections_bp.route("/inspections/<int:id>")
@login_required
@admin_required
def view_inspection(id):
    inspection = db.session.get(Inspection, id)
    if not inspection:
        abort(404)

    items = (
        db.session.query(InspectionItem)
        .join(Asset, InspectionItem.asset_id == Asset.id)
        .outerjoin(Location, Asset.location_id == Location.id)
        .filter(InspectionItem.inspection_id == id)
        .order_by(Location.name.asc().nullslast(), Asset.codigo_interno)
        .all()
    )

    return render_template("inspections/detail.html", inspection=inspection, items=items)


@inspections_bp.route("/inspections/<int:id>/checklist", methods=["GET", "POST"])
@login_required
@admin_required
def checklist(id):
    inspection = db.session.get(Inspection, id)
    if not inspection:
        abort(404)

    if inspection.status == "completada":
        flash("Esta inspeccion ya esta completada y no puede editarse.", "warning")
        return redirect(url_for("inspections.view_inspection", id=id))

    if request.method == "POST":
        for item in inspection.items:
            prefix = f"item_{item.asset_id}"
            item.location_verified = request.form.get(f"{prefix}_verified") == "on"
            item.location_found_id = request.form.get(f"{prefix}_location_found") or None
            item.notes = request.form.get(f"{prefix}_notes", "").strip() or None

        if request.form.get("mark_complete") == "1":
            inspection.status = "completada"
            flash("Inspeccion completada y guardada.", "success")
        else:
            flash("Checklist guardado como borrador.", "success")

        db.session.commit()
        return redirect(url_for("inspections.view_inspection", id=id))

    items = (
        db.session.query(InspectionItem)
        .join(Asset, InspectionItem.asset_id == Asset.id)
        .outerjoin(Location, Asset.location_id == Location.id)
        .filter(InspectionItem.inspection_id == id)
        .order_by(Location.name.asc().nullslast(), Asset.codigo_interno)
        .all()
    )

    locations = Location.query.order_by(Location.name).all()

    return render_template("inspections/checklist.html", inspection=inspection, items=items, locations=locations)


@inspections_bp.route("/inspections/<int:id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_inspection(id):
    inspection = db.session.get(Inspection, id)
    if inspection:
        db.session.delete(inspection)
        db.session.commit()
        flash("Inspeccion eliminada correctamente.", "success")
    return redirect(url_for("inspections.list_inspections"))


@inspections_bp.route("/inspections/<int:id>/export/csv")
@login_required
@admin_required
def export_inspection_csv(id):
    inspection = db.session.get(Inspection, id)
    if not inspection:
        abort(404)
    csv_data = export_inspections_csv([inspection])
    response = make_response(csv_data)
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = f"attachment; filename=inspeccion_{id}.csv"
    return response


@inspections_bp.route("/inspections/<int:id>/export/pdf")
@login_required
@admin_required
def export_inspection_pdf(id):
    inspection = db.session.get(Inspection, id)
    if not inspection:
        abort(404)
    pdf_data = export_inspections_pdf([inspection])
    response = make_response(pdf_data)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"attachment; filename=inspeccion_{id}.pdf"
    return response


@inspections_bp.route("/inspections/export/csv")
@login_required
@admin_required
def export_csv():
    status = request.args.get("status", "").strip()

    query = Inspection.query
    if status:
        query = query.filter_by(status=status)

    inspections = query.order_by(Inspection.inspection_date.desc()).all()
    csv_data = export_inspections_csv(inspections)
    response = make_response(csv_data)
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=inspecciones.csv"
    return response


@inspections_bp.route("/inspections/export/pdf")
@login_required
@admin_required
def export_pdf():
    status = request.args.get("status", "").strip()

    query = Inspection.query
    if status:
        query = query.filter_by(status=status)

    inspections = query.order_by(Inspection.inspection_date.desc()).all()
    pdf_data = export_inspections_pdf(inspections)
    response = make_response(pdf_data)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "attachment; filename=inspecciones.pdf"
    return response
