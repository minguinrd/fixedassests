from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app import db
from app.models import AssetMovement, InspectionItem, Location
from app.utils.decorators import admin_required

locations_bp = Blueprint("locations", __name__)


@locations_bp.route("/locations")
@login_required
@admin_required
def list_locations():
    locations = Location.query.order_by(Location.name).all()
    return render_template("locations/list.html", locations=locations)


@locations_bp.route("/locations/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_location():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("El nombre es obligatorio.", "danger")
        elif Location.query.filter_by(name=name).first():
            flash("Ya existe una ubicacion con ese nombre.", "danger")
        else:
            loc = Location(name=name, description=description)
            db.session.add(loc)
            db.session.commit()
            flash("Ubicacion creada correctamente.", "success")
            return redirect(url_for("locations.list_locations"))

    return render_template("locations/form.html", location=None)


@locations_bp.route("/locations/<int:loc_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_location(loc_id):
    loc = db.session.get(Location, loc_id)
    if not loc:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("El nombre es obligatorio.", "danger")
        else:
            existing = Location.query.filter_by(name=name).first()
            if existing and existing.id != loc.id:
                flash("Ya existe una ubicacion con ese nombre.", "danger")
            else:
                loc.name = name
                loc.description = description
                db.session.commit()
                flash("Ubicacion actualizada correctamente.", "success")
                return redirect(url_for("locations.list_locations"))

    return render_template("locations/form.html", location=loc)


@locations_bp.route("/locations/<int:loc_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_location(loc_id):
    loc = db.session.get(Location, loc_id)
    if loc:
        if loc.assets:
            flash("No se puede eliminar una ubicacion que tiene activos asignados.", "danger")
        elif (
            AssetMovement.query.filter(
                db.or_(AssetMovement.from_location_id == loc.id, AssetMovement.to_location_id == loc.id)
            ).first()
            or InspectionItem.query.filter_by(location_found_id=loc.id).first()
        ):
            flash("No se puede eliminar una ubicacion con movimientos o inspecciones registradas.", "danger")
        else:
            db.session.delete(loc)
            db.session.commit()
            flash("Ubicacion eliminada correctamente.", "success")
    return redirect(url_for("locations.list_locations"))
