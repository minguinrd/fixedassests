from flask import Blueprint, current_app, jsonify, render_template, url_for

from app.utils.helpers import get_or_create_settings

pwa_bp = Blueprint("pwa", __name__)

THEME_COLOR = "#1e3a5f"


@pwa_bp.route("/manifest.webmanifest")
def manifest():
    app_name = get_or_create_settings().app_name
    icons = [
        {
            "src": url_for("static", filename=f"icons/icon-{size}.png"),
            "sizes": f"{size}x{size}",
            "type": "image/png",
            "purpose": purpose,
        }
        for size in (192, 512)
        for purpose in ("any", "maskable")
    ]
    response = jsonify(
        id="/",
        name=app_name,
        short_name=app_name,
        lang="es",
        start_url=url_for("dashboard.index"),
        scope="/",
        display="standalone",
        background_color="#f3f4f6",
        theme_color=THEME_COLOR,
        icons=icons,
        shortcuts=[
            {"name": "Nuevo Activo", "url": url_for("assets.create_asset")},
            {"name": "Activos", "url": url_for("assets.list_assets")},
        ],
    )
    response.mimetype = "application/manifest+json"
    return response


@pwa_bp.route("/sw.js")
def service_worker():
    # Served from the root because a worker only controls pages under its own path.
    response = current_app.send_static_file("sw.js")
    response.headers["Cache-Control"] = "no-cache"
    return response


@pwa_bp.route("/offline")
def offline():
    return render_template("offline.html")
