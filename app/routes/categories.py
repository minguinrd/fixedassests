from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Category
from app.utils.decorators import admin_required

categories_bp = Blueprint("categories", __name__)


@categories_bp.route("/categories")
@login_required
@admin_required
def list_categories():
    categories = Category.query.order_by(Category.name).all()
    return render_template("categories/list.html", categories=categories)


@categories_bp.route("/categories/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_category():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("El nombre es obligatorio.", "danger")
        elif Category.query.filter_by(name=name).first():
            flash("Ya existe una categoria con ese nombre.", "danger")
        else:
            cat = Category(name=name, description=description)
            db.session.add(cat)
            db.session.commit()
            flash("Categoria creada correctamente.", "success")
            return redirect(url_for("categories.list_categories"))

    return render_template("categories/form.html", category=None)


@categories_bp.route("/categories/<int:cat_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_category(cat_id):
    cat = db.session.get(Category, cat_id)
    if not cat:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("El nombre es obligatorio.", "danger")
        else:
            existing = Category.query.filter_by(name=name).first()
            if existing and existing.id != cat.id:
                flash("Ya existe una categoria con ese nombre.", "danger")
            else:
                cat.name = name
                cat.description = description
                db.session.commit()
                flash("Categoria actualizada correctamente.", "success")
                return redirect(url_for("categories.list_categories"))

    return render_template("categories/form.html", category=cat)


@categories_bp.route("/categories/<int:cat_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_category(cat_id):
    cat = db.session.get(Category, cat_id)
    if cat:
        if cat.assets:
            flash("No se puede eliminar una categoria que tiene activos asignados.", "danger")
        else:
            db.session.delete(cat)
            db.session.commit()
            flash("Categoria eliminada correctamente.", "success")
    return redirect(url_for("categories.list_categories"))
