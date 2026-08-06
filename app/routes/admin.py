import os
import shutil
import uuid
from datetime import datetime

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app import db
from app.models import AuditLog, Settings
from app.utils import format_local_time
from app.utils.decorators import admin_required
from app.utils.helpers import get_or_create_settings

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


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


def _get_db_path():
    db_uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
    if db_uri.startswith("sqlite:///"):
        return db_uri[len("sqlite:///"):]
    return None


def _get_backups_dir():
    backups_dir = os.path.join(current_app.instance_path, "backups")
    os.makedirs(backups_dir, exist_ok=True)
    return backups_dir


@admin_bp.route("/backup")
@login_required
@admin_required
def backup_download():
    db_path = _get_db_path()
    if not db_path or not os.path.exists(db_path):
        flash("Base de datos no encontrada.", "danger")
        return redirect(url_for("assets.list_assets"))

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"fixedassets_backup_{timestamp}.db"

    return send_file(
        os.path.abspath(db_path),
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=filename,
    )


@admin_bp.route("/backup/save")
@login_required
@admin_required
def backup_save():
    db_path = _get_db_path()
    if not db_path or not os.path.exists(db_path):
        flash("Base de datos no encontrada.", "danger")
        return redirect(url_for("admin.backup_restore_page"))

    backups_dir = _get_backups_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"fixedassets_{timestamp}.db"
    backup_path = os.path.join(backups_dir, backup_filename)

    shutil.copy2(os.path.abspath(db_path), backup_path)
    _log_audit("backup", "database", details=f"Created backup {backup_filename}")
    flash(f"Respaldo guardado: {backup_filename}", "success")
    return redirect(url_for("admin.backup_restore_page"))


@admin_bp.route("/backup/download/<filename>")
@login_required
@admin_required
def backup_download_file(filename):
    if not filename.endswith(".db") or "/" in filename or "\\" in filename:
        flash("Nombre de archivo no valido.", "danger")
        return redirect(url_for("admin.backup_restore_page"))

    backups_dir = _get_backups_dir()
    filepath = os.path.join(backups_dir, filename)

    if not os.path.exists(filepath):
        flash("Respaldo no encontrado.", "danger")
        return redirect(url_for("admin.backup_restore_page"))

    return send_file(
        os.path.abspath(filepath),
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=filename,
    )


@admin_bp.route("/backup/delete/<filename>", methods=["POST"])
@login_required
@admin_required
def backup_delete(filename):
    if not filename.endswith(".db") or "/" in filename or "\\" in filename:
        flash("Nombre de archivo no valido.", "danger")
        return redirect(url_for("admin.backup_restore_page"))

    backups_dir = _get_backups_dir()
    filepath = os.path.join(backups_dir, filename)

    if not os.path.exists(filepath):
        flash("Respaldo no encontrado.", "danger")
        return redirect(url_for("admin.backup_restore_page"))

    os.remove(filepath)
    _log_audit("delete", "backup", details=f"Deleted backup {filename}")
    flash(f"Respaldo eliminado: {filename}", "success")
    return redirect(url_for("admin.backup_restore_page"))


@admin_bp.route("/restore", methods=["GET", "POST"])
@login_required
@admin_required
def restore():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("Seleccione un archivo de base de datos.", "warning")
            return redirect(url_for("admin.restore"))

        if not file.filename.endswith(".db"):
            flash("El archivo debe ser un archivo .db", "danger")
            return redirect(url_for("admin.restore"))

        db_path = _get_db_path()
        if not db_path:
            flash("Configuracion de base de datos no encontrada.", "danger")
            return redirect(url_for("admin.restore"))

        abs_db_path = os.path.abspath(db_path)

        backups_dir = _get_backups_dir()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pre_restore_backup = os.path.join(backups_dir, f"pre_restore_{timestamp}.db")
        shutil.copy2(abs_db_path, pre_restore_backup)

        file.save(abs_db_path)
        _log_audit("restore", "database", details="Database restored from uploaded file")
        flash("Base de datos restaurada correctamente. Se creo un respaldo de seguridad previo.", "success")
        return redirect(url_for("assets.list_assets"))

    return redirect(url_for("admin.backup_restore_page"))


@admin_bp.route("/")
@login_required
@admin_required
def backup_restore_page():
    backups_dir = _get_backups_dir()
    backups = []
    for f in sorted(os.listdir(backups_dir), reverse=True):
        if f.endswith(".db"):
            stat = os.stat(os.path.join(backups_dir, f))
            backups.append({
                "filename": f,
                "size": f"{stat.st_size / 1024:.1f} KB",
                "date": format_local_time(datetime.fromtimestamp(stat.st_mtime), "%d/%m/%Y %H:%M:%S"),
            })

    return render_template("admin/backup_restore.html", backups=backups)


@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
@admin_required
def settings_page():
    settings = get_or_create_settings()

    if request.method == "POST":
        app_name = request.form.get("app_name", "").strip()
        if not app_name:
            flash("El nombre de la aplicacion es requerido.", "danger")
            return redirect(url_for("admin.settings_page"))

        settings.app_name = app_name

        logo = request.files.get("logo")
        if logo and logo.filename:
            ext = logo.filename.rsplit(".", 1)[-1].lower()
            if ext not in ("png", "jpg", "jpeg", "svg", "webp"):
                flash("Formato de logo no valido. Use PNG, JPG, SVG o WebP.", "danger")
                return redirect(url_for("admin.settings_page"))

            images_dir = os.path.join(current_app.static_folder, "images")
            os.makedirs(images_dir, exist_ok=True)

            if settings.logo_path:
                old_path = os.path.join(current_app.static_folder, settings.logo_path)
                if os.path.exists(old_path):
                    os.remove(old_path)

            filename = f"logo_{uuid.uuid4().hex[:12]}.{ext}"
            logo.save(os.path.join(images_dir, filename))
            settings.logo_path = f"images/{filename}"

        db.session.commit()
        _log_audit("update", "settings", details=f"Updated app settings: {app_name}")
        flash("Configuracion guardada correctamente.", "success")
        return redirect(url_for("admin.settings_page"))

    return render_template("admin/settings.html")
