import logging
import os

from flask import Flask, render_template
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from app.utils import format_local_time, to_local_time

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)

login_manager.login_view = "auth.login"
login_manager.login_message = "Por favor inicie sesion."
login_manager.session_protection = "strong"


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object("config.Config")

    os.makedirs(app.instance_path, exist_ok=True)

    db_path = os.path.join(app.instance_path, "fixedassets.db")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", f"sqlite:///{db_path}"
    )

    app.secret_key = app.config["SECRET_KEY"]

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    app.jinja_env.filters["to_local"] = to_local_time
    app.jinja_env.filters["to_local_str"] = format_local_time

    _setup_logging(app)
    _register_security_headers(app)
    _register_error_handlers(app)
    _register_blueprints(app)
    _register_context_processors(app)

    with app.app_context():
        db.create_all()
        from app.models import Settings
        if not Settings.query.first():
            db.session.add(Settings(app_name="Activos Fijos"))
            db.session.commit()

    return app


def _setup_logging(app):
    logging.basicConfig(
        level=logging.DEBUG if app.config.get("DEBUG") else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    app.logger.info("Application started")


def _register_security_headers(app):
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if not app.config.get("DEBUG"):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


def _register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403


def _register_blueprints(app):
    from app.routes.auth import auth_bp
    from app.routes.assets import assets_bp
    from app.routes.categories import categories_bp
    from app.routes.locations import locations_bp
    from app.routes.admin import admin_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.inspections import inspections_bp
    from app.routes.pwa import pwa_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(assets_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(locations_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(inspections_bp)
    app.register_blueprint(pwa_bp)


def _register_context_processors(app):
    @app.context_processor
    def inject_settings():
        from app.utils.helpers import get_or_create_settings
        settings = get_or_create_settings()
        return dict(settings=settings)
