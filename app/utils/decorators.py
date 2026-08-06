from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash("No tiene permisos para acceder a esta pagina.", "danger")
            return redirect(url_for("assets.list_assets"))
        return f(*args, **kwargs)

    return decorated_function
