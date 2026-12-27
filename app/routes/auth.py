from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, limiter
from app.models import AssetMovement, AuditLog, Inspection, User
from app.utils.audit import log_audit
from app.utils.decorators import admin_required

auth_bp = Blueprint("auth", __name__)

ROLES = ("user", "admin")


def _safe_next(target):
    """Return target only if it is a path on this site (browsers read '\\' as '/' and drop tabs/newlines)."""
    if not target or not target.startswith("/") or target.startswith("//"):
        return None
    return None if any(c in target for c in "\\\t\r\n") else target


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5/minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            log_audit("login", "user", user.id, f"User {user.username} logged in")
            next_page = _safe_next(request.args.get("next"))
            flash("Sesion iniciada correctamente.", "success")
            return redirect(next_page or url_for("dashboard.index"))
        else:
            log_audit("login_failed", "user", details=f"Failed login attempt for {username}")
            flash("Usuario o contrasena incorrectos.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    log_audit("logout", "user", current_user.id, f"User {current_user.username} logged out")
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
            log_audit("password_change", "user", current_user.id)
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
        elif role not in ROLES:
            flash("Rol no valido.", "danger")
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
            log_audit("create", "user", user.id, f"Created user {username}")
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
        full_name = request.form.get("full_name", "").strip()
        role = request.form.get("role", "user")
        new_password = request.form.get("password", "").strip()

        if not full_name:
            flash("El nombre completo es obligatorio.", "danger")
        elif role not in ROLES:
            flash("Rol no valido.", "danger")
        elif user.id == current_user.id and role != "admin":
            flash("No puede quitarse a si mismo el rol de administrador.", "danger")
        else:
            user.full_name = full_name
            user.role = role
            if new_password:
                user.password_hash = generate_password_hash(new_password)

            db.session.commit()
            log_audit("update", "user", user.id, f"Updated user {user.username}")
            flash("Usuario actualizado correctamente.", "success")
            return redirect(url_for("auth.list_users"))

    return render_template("auth/user_form.html", user=user)


@auth_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash("Usuario no encontrado.", "danger")
    elif user.id == current_user.id:
        flash("No se puede eliminar el usuario actual.", "danger")
    elif (
        Inspection.query.filter_by(user_id=user.id).first()
        or AssetMovement.query.filter_by(user_id=user.id).first()
    ):
        flash("No se puede eliminar un usuario con inspecciones o movimientos registrados.", "danger")
    else:
        username = user.username
        # SQLite reuses ids: a stale reference would point to the next user created.
        AuditLog.query.filter_by(user_id=user.id).update({"user_id": None})
        db.session.delete(user)
        db.session.commit()
        log_audit("delete", "user", user_id, f"Deleted user {username}")
        flash("Usuario eliminado correctamente.", "success")

    return redirect(url_for("auth.list_users"))
