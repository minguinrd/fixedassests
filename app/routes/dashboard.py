import csv
import io

from flask import Blueprint, flash, make_response, redirect, render_template, request, send_file, url_for
from flask_login import login_required
from sqlalchemy import func

from app import db
from app.models import Asset, AssetMovement, Category, Location, STATUSES, STATUS_MAP
from app.utils.decorators import admin_required
from app.utils import format_local_time
from app.utils.export import export_assets_csv, export_assets_pdf, export_movements_csv, export_movements_pdf

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    total_assets = Asset.query.count()

    status_counts = dict(
        db.session.query(Asset.status, func.count(Asset.id))
        .group_by(Asset.status)
        .all()
    )

    category_counts = dict(
        db.session.query(
            db.func.coalesce(Category.name, "Sin categoria"),
            func.count(Asset.id)
        )
        .outerjoin(Category, Asset.category_id == Category.id)
        .group_by(Category.name)
        .all()
    )

    location_counts = dict(
        db.session.query(
            db.func.coalesce(Location.name, "Sin ubicacion"),
            func.count(Asset.id)
        )
        .outerjoin(Location, Asset.location_id == Location.id)
        .group_by(Location.name)
        .all()
    )

    recent_movements = AssetMovement.query.order_by(AssetMovement.moved_at.desc()).limit(10).all()
    recent_assets = Asset.query.order_by(Asset.created_at.desc()).limit(10).all()

    return render_template(
        "dashboard/index.html",
        total_assets=total_assets,
        status_counts=status_counts,
        status_map=STATUS_MAP,
        category_counts=category_counts,
        location_counts=location_counts,
        recent_movements=recent_movements,
        recent_assets=recent_assets,
    )


@dashboard_bp.route("/reports")
@login_required
def reports():
    report_type = request.args.get("type", "category")

    report_data = {}
    assets = []

    if report_type == "category":
        categories = Category.query.order_by(Category.name).all()
        for cat in categories:
            cat_assets = Asset.query.filter_by(category_id=cat.id).all()
            report_data[cat.name] = cat_assets
        uncat = Asset.query.filter_by(category_id=None).all()
        if uncat:
            report_data["Sin categoria"] = uncat
        assets = Asset.query.all()
    elif report_type == "location":
        locations = Location.query.order_by(Location.name).all()
        for loc in locations:
            loc_assets = Asset.query.filter_by(location_id=loc.id).all()
            report_data[loc.name] = loc_assets
        unloc = Asset.query.filter_by(location_id=None).all()
        if unloc:
            report_data["Sin ubicacion"] = unloc
        assets = Asset.query.all()
    elif report_type == "status":
        for key, label in STATUSES:
            report_data[label] = Asset.query.filter_by(status=key).all()
        assets = Asset.query.all()
    elif report_type == "movements":
        assets = []
    elif report_type == "full":
        all_assets = Asset.query.order_by(Asset.codigo_interno).all()
        for asset in all_assets:
            loc_name = asset.location.name if asset.location else "Sin ubicacion"
            if loc_name not in report_data:
                report_data[loc_name] = []
            report_data[loc_name].append(asset)

    movements = []
    if report_type == "movements":
        all_movements = AssetMovement.query.order_by(AssetMovement.moved_at.desc()).all()
        for m in all_movements:
            dest = m.to_location.name if m.to_location else "Sin ubicacion"
            if dest not in report_data:
                report_data[dest] = []
            report_data[dest].append(m)

    return render_template(
        "dashboard/reports.html",
        report_type=report_type,
        report_data=report_data,
        assets=assets,
        movements=movements,
        status_map=STATUS_MAP,
    )


@dashboard_bp.route("/reports/export/<report_type>/<fmt>")
@login_required
def export_report(report_type, fmt):
    if report_type == "full":
        assets = Asset.query.order_by(Asset.location_id, Asset.codigo_interno).all()
        if fmt == "csv":
            csv_data = export_assets_csv(assets)
            response = make_response(csv_data)
            response.headers["Content-Type"] = "text/csv; charset=utf-8"
            response.headers["Content-Disposition"] = "attachment; filename=inventario_completo.csv"
            return response
        elif fmt == "pdf":
            pdf_data = export_assets_pdf(assets)
            response = make_response(pdf_data)
            response.headers["Content-Type"] = "application/pdf"
            response.headers["Content-Disposition"] = "attachment; filename=inventario_completo.pdf"
            return response

    elif report_type == "movements":
        movements = AssetMovement.query.order_by(AssetMovement.to_location_id, AssetMovement.moved_at.desc()).all()
        if fmt == "csv":
            csv_data = export_movements_csv(movements)
            response = make_response(csv_data)
            response.headers["Content-Type"] = "text/csv; charset=utf-8"
            response.headers["Content-Disposition"] = "attachment; filename=historial_movimientos.csv"
            return response
        elif fmt == "pdf":
            pdf_data = export_movements_pdf(movements)
            response = make_response(pdf_data)
            response.headers["Content-Type"] = "application/pdf"
            response.headers["Content-Disposition"] = "attachment; filename=historial_movimientos.pdf"
            return response

    elif report_type in ("category", "location", "status"):
        assets = Asset.query.order_by(Asset.location_id, Asset.codigo_interno).all()
        if report_type == "category":
            title = "Inventario por Categoria"
        elif report_type == "location":
            title = "Inventario por Ubicacion"
        else:
            title = "Inventario por Estado"

        if fmt == "csv":
            csv_data = export_assets_csv(assets)
            response = make_response(csv_data)
            response.headers["Content-Type"] = "text/csv; charset=utf-8"
            response.headers["Content-Disposition"] = f"attachment; filename={report_type}_activos.csv"
            return response
        elif fmt == "pdf":
            pdf_data = export_assets_pdf(assets)
            response = make_response(pdf_data)
            response.headers["Content-Type"] = "application/pdf"
            response.headers["Content-Disposition"] = f"attachment; filename={report_type}_activos.pdf"
            return response

    flash("Tipo de reporte o formato no valido.", "danger")
    return redirect(url_for("dashboard.reports"))
