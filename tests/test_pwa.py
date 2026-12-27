def test_manifest_is_public_and_uses_configured_name(client, db):
    from app.models import Settings

    db.session.add(Settings(app_name="Inventario MSP"))
    db.session.commit()

    response = client.get("/manifest.webmanifest")
    assert response.status_code == 200
    assert response.mimetype == "application/manifest+json"
    manifest = response.get_json(force=True)
    assert manifest["name"] == "Inventario MSP"
    assert manifest["display"] == "standalone"
    assert {"192x192", "512x512"} <= {icon["sizes"] for icon in manifest["icons"]}
    for icon in manifest["icons"]:
        assert client.get(icon["src"]).data.startswith(b"\x89PNG")


def test_service_worker_is_served_from_root_and_revalidated(client):
    response = client.get("/sw.js")
    assert response.status_code == 200
    assert response.mimetype == "text/javascript"
    assert "no-cache" in response.headers["Cache-Control"]


def test_offline_page_is_public_and_needs_no_other_files(client):
    html = client.get("/offline").get_data(as_text=True)
    assert "Sin conexion" in html
    assert "src=" not in html and "stylesheet" not in html


def test_mobile_tab_bar_marks_current_page(auth_client):
    html = auth_client.get("/movements").get_data(as_text=True)
    nav = html[html.index('id="tab-bar"'):]
    nav = nav[:nav.index("</nav>")]
    assert nav.count('aria-current="page"') == 1
    assert nav.index("/movements") < nav.index('aria-current="page"') < nav.index("Historial")


def test_login_page_has_no_tab_bar(client):
    assert 'id="tab-bar"' not in client.get("/login").get_data(as_text=True)
