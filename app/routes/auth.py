from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, limiter
from app.models import AuditLog, User
from app.utils.decorators import admin_required

auth_bp = Blueprint("auth", __name__)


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


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5/minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            _log_audit("login", "user", user.id, f"User {user.username} logged in")
            next_page = request.args.get("next")
            flash("Sesion iniciada correctamente.", "success")
            return redirect(next_page or url_for("dashboard.index"))
        else:
            _log_audit("login_failed", "user", details=f"Failed login attempt for {username}")
            flash("Usuario o contrasena incorrectos.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    _log_audit("logout", "user", current_user.id, f"User {current_user.username} logged out")
    logout_user()
    flash("Sesion cerrada.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not check_password_hash(current_user.password_hash, current_password):
            flash("Contrasena actual incorrecta.", "danger")
        elif new_password != confirm_password:
            flash("Las contrasenas nuevas no coinciden.", "danger")
        elif len(new_password) < 6:
            flash("La contrasena debe tener al menos 6 caracteres.", "danger")
        else:
            current_user.password_hash = generate_password_hash(new_password)
            db.session.commit()
            _log_audit("password_change", "user", current_user.id)
            flash("Contrasena actualizada correctamente.", "success")

    return render_template("auth/profile.html")


@auth_bp.route("/users")
@login_required
@admin_required
def list_users():
    users = User.query.all()
    return render_template("auth/users.html", users=users)


@auth_bp.route("/users/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_user():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        full_name = request.form.get("full_name", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")

        if not username or not full_name or not password:
            flash("Todos los campos son obligatorios.", "danger")
        elif User.query.filter_by(username=username).first():
            flash("El nombre de usuario ya existe.", "danger")
        else:
            user = User(
                username=username,
                full_name=full_name,
                password_hash=generate_password_hash(password),
                role=role,
            )
            db.session.add(user)
            db.session.commit()
            _log_audit("create", "user", user.id, f"Created user {username}")
            flash("Usuario creado correctamente.", "success")
            return redirect(url_for("auth.list_users"))

    return render_template("auth/user_form.html")


@auth_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash("Usuario no encontrado.", "danger")
        return redirect(url_for("auth.list_users"))

    if request.method == "POST":
        user.full_name = request.form.get("full_name", "").strip()
        user.role = request.form.get("role", "user")
        new_password = request.form.get("password", "").strip()

        if new_password:
            user.password_hash = generate_password_hash(new_password)

        db.session.commit()
        _log_audit("update", "user", user.id, f"Updated user {user.username}")
        flash("Usuario actualizado correctamente.", "success")
        return redirect(url_for("auth.list_users"))

    return render_template("auth/user_form.html", user=user)


@auth_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if user and user.id != current_user.id:
        username = user.username
        db.session.delete(user)
        db.session.commit()
        _log_audit("delete", "user", user_id, f"Deleted user {username}")
        flash("Usuario eliminado correctamente.", "success")
    else:
        flash("No se puede eliminar el usuario actual.", "danger")

    return redirect(url_for("auth.list_users"))
