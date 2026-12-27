import csv
import io
import os
import sqlite3
import time
from pathlib import Path

import pytest

from app import create_app, limiter
from app import db as _db
from app.models import (
    Asset,
    AssetMovement,
    AuditLog,
    Category,
    Inspection,
    InspectionItem,
    Location,
    User,
)

MARKUP = "Monitor <24 & <b>roto"


def add(*objs):
    _db.session.add_all(objs)
    _db.session.commit()
    return objs[0]


def make_asset(code="FA-TEST0001", description="Laptop", **kwargs):
    return add(Asset(codigo_interno=code, description=description, **kwargs))


def make_user(username="otro", role="user"):
    return add(User(username=username, full_name="Otro", password_hash="x", role=role))


def current_admin():
    return User.query.filter_by(username="testadmin").one()


# --- assets ---

def test_edit_form_leaves_null_fields_empty(auth_client):
    asset = make_asset()
    html = auth_client.get(f"/{asset.id}/edit").get_data(as_text=True)
    assert 'value="None"' not in html


@pytest.mark.parametrize("url", [
    "/?category_id=abc&location_id=abc",
    "/movements?asset_id=abc",
    "/movements/export/csv?asset_id=abc",
    "/movements/export/pdf?asset_id=abc",
])
def test_non_numeric_filters_do_not_crash(auth_client, url):
    assert auth_client.get(url).status_code == 200


def test_search_cannot_break_out_of_page_size_script(auth_client):
    payload = "');alert(1)//"
    make_asset(description=payload)
    html = auth_client.get("/", query_string={"group_by": "flat", "search": payload}).get_data(as_text=True)
    line = next(l for l in html.splitlines() if 'onchange="window.location' in l)
    assert "alert(1)" not in line


@pytest.mark.parametrize("override", [
    {"description": "  "},
    {"status": "inventado"},
    {"category_id": "abc"},
    {"location_id": "999"},
])
def test_invalid_asset_data_is_rejected(auth_client, override):
    data = {"description": "Laptop", "status": "activo", **override}
    assert auth_client.post("/create", data=data).status_code == 200
    assert Asset.query.count() == 0

    asset = make_asset(description="Original")
    assert auth_client.post(f"/{asset.id}/edit", data=data).status_code == 200
    _db.session.expire_all()
    assert (asset.description, asset.status) == ("Original", "activo")


def test_location_change_records_movement(auth_client):
    loc = add(Location(name="Almacen"))
    asset = make_asset()
    auth_client.post(f"/{asset.id}/edit", data={
        "description": "Laptop", "status": "activo", "location_id": loc.id, "movement_notes": "traslado",
    })
    movement = AssetMovement.query.one()
    assert (movement.from_location_id, movement.to_location_id, movement.notes) == (None, loc.id, "traslado")


def test_import_with_many_bad_rows_keeps_session_cookie_small(auth_client):
    csv_text = "header\n" + "x\n" * 5000
    response = auth_client.post("/import", data={"file": (io.BytesIO(csv_text.encode()), "a.csv")})
    assert all(len(c) < 4000 for c in response.headers.getlist("Set-Cookie"))


# --- exports ---

def test_pdf_exports_accept_markup_characters(auth_client):
    asset = make_asset(description=MARKUP)
    admin = current_admin()
    add(AssetMovement(asset_id=asset.id, user_id=admin.id, notes=MARKUP))
    inspection = add(Inspection(user_id=admin.id))
    add(InspectionItem(inspection_id=inspection.id, asset_id=asset.id, notes=MARKUP))

    for url in ("/export/pdf", "/movements/export/pdf", f"/inspections/{inspection.id}/export/pdf"):
        response = auth_client.get(url)
        assert response.status_code == 200
        assert response.data.startswith(b"%PDF")


def test_category_report_is_ordered_by_category(auth_client):
    zeta, alfa = Category(name="Zeta"), Category(name="Alfa")
    add(zeta, alfa)
    make_asset("FA-1", category_id=zeta.id)
    make_asset("FA-2", category_id=alfa.id)
    body = auth_client.get("/reports/export/category/csv").get_data(as_text=True)
    assert body.index("FA-2") < body.index("FA-1")


def test_unknown_report_export_redirects(auth_client):
    assert auth_client.get("/reports/export/full/xml").status_code == 302
    assert auth_client.get("/reports/export/nope/csv").status_code == 302


def test_status_chart_uses_labels(auth_client):
    html = auth_client.get("/dashboard").get_data(as_text=True)
    assert '"baja": "Dado de Baja"' in html


def test_barcodes_do_not_share_temp_files(auth_client):
    asset = make_asset("FA-TMPCHECK")
    for path in ("barcode", "print-label", "label-preview"):
        assert auth_client.get(f"/{asset.id}/{path}").data.startswith(b"\x89PNG")
    assert not list(Path("/tmp/barcodes").glob("FA-TMPCHECK*"))


# --- auth ---

@pytest.mark.parametrize("target", ["https://evil.test", "//evil.test", "/\\evil.test", "/\t/evil.test"])
def test_login_ignores_external_next(auth_client, target):
    auth_client.get("/logout")
    response = auth_client.post(
        "/login", query_string={"next": target}, data={"username": "testadmin", "password": "testpass123"}
    )
    assert response.headers["Location"] == "/dashboard"


def test_login_follows_local_next(auth_client):
    auth_client.get("/logout")
    response = auth_client.post(
        "/login?next=/movements", data={"username": "testadmin", "password": "testpass123"}
    )
    assert response.headers["Location"] == "/movements"


def test_viewing_login_page_is_not_rate_limited(client):
    limiter.enabled = True
    try:
        assert {client.get("/login").status_code for _ in range(8)} == {200}
        assert [client.post("/login", data={}).status_code for _ in range(6)][-1] == 429
    finally:
        limiter.reset()
        limiter.enabled = False


@pytest.mark.parametrize("history", ["inspection", "movement"])
def test_user_with_history_cannot_be_deleted(auth_client, history):
    user = make_user()
    if history == "inspection":
        add(Inspection(user_id=user.id))
    else:
        add(AssetMovement(asset_id=make_asset().id, user_id=user.id))
    assert auth_client.post(f"/users/{user.id}/delete").status_code == 302
    assert User.query.filter_by(username="otro").count() == 1


def test_deleting_user_detaches_audit_log(auth_client):
    user = make_user()
    log_id = add(AuditLog(user_id=user.id, action="login", resource="user")).id
    auth_client.post(f"/users/{user.id}/delete")
    assert User.query.filter_by(username="otro").count() == 0
    _db.session.expire_all()
    assert _db.session.get(AuditLog, log_id).user_id is None


def test_admin_cannot_demote_self(auth_client):
    admin = current_admin()
    auth_client.post(f"/users/{admin.id}/edit", data={"full_name": "Test Admin", "role": "user"})
    _db.session.expire_all()
    assert current_admin().role == "admin"


def test_edit_user_rejects_invalid_data(auth_client):
    user = make_user()
    auth_client.post(f"/users/{user.id}/edit", data={"full_name": "", "role": "user"})
    auth_client.post(f"/users/{user.id}/edit", data={"full_name": "Nuevo", "role": "root"})
    _db.session.expire_all()
    assert (user.full_name, user.role) == ("Otro", "user")


# --- locations ---

@pytest.mark.parametrize("field", ["from_location_id", "to_location_id"])
def test_location_with_movement_history_cannot_be_deleted(auth_client, field):
    loc = add(Location(name="Almacen"))
    add(AssetMovement(asset_id=make_asset().id, user_id=current_admin().id, **{field: loc.id}))
    auth_client.post(f"/locations/{loc.id}/delete")
    assert Location.query.count() == 1


def test_location_found_in_inspection_cannot_be_deleted(auth_client):
    loc = add(Location(name="Almacen"))
    inspection = add(Inspection(user_id=current_admin().id))
    add(InspectionItem(inspection_id=inspection.id, asset_id=make_asset().id, location_found_id=loc.id))
    auth_client.post(f"/locations/{loc.id}/delete")
    assert Location.query.count() == 1


# --- backups (need a real database file) ---

@pytest.fixture
def file_client(app, tmp_path, monkeypatch):
    from werkzeug.security import generate_password_hash

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'live.db'}")
    file_app = create_app()
    file_app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    file_app.instance_path = str(tmp_path)
    with file_app.app_context():
        add(User(username="a", full_name="A", password_hash=generate_password_hash("p"), role="admin"))
    client = file_app.test_client()
    client.post("/login", data={"username": "a", "password": "p"})
    yield client
    with file_app.app_context():
        _db.engine.dispose()


def upload(client, content):
    return client.post("/admin/restore", data={"file": (io.BytesIO(content), "x.db")})


def other_sqlite(tmp_path):
    path = tmp_path / "other.sqlite"
    conn = sqlite3.connect(path)
    conn.execute("create table t (id integer)")
    conn.commit()
    conn.close()
    return path.read_bytes()


def test_restore_rejects_files_that_are_not_app_databases(file_client, tmp_path):
    for content in (b"not a database", b"", other_sqlite(tmp_path)):
        upload(file_client, content)
        assert file_client.get("/users").status_code == 200


def test_save_then_restore_round_trip(file_client, tmp_path):
    file_client.get("/admin/backup/save")
    backup = next((tmp_path / "backups").glob("fixedassets_*.db"))
    file_client.post("/categories/create", data={"name": "Posterior"})
    assert b"Posterior" in file_client.get("/categories").data

    assert upload(file_client, backup.read_bytes()).status_code == 302
    assert b"Posterior" not in file_client.get("/categories").data
    assert list((tmp_path / "backups").glob("pre_restore_*.db"))


def test_backup_date_is_independent_of_server_timezone(file_client, tmp_path, monkeypatch):
    backups = tmp_path / "backups"
    backups.mkdir()
    path = backups / "x.db"
    path.write_bytes(b"")
    os.utime(path, (1735732800, 1735732800))  # 2025-01-01 12:00 UTC
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    time.tzset()
    try:
        assert b"01/01/2025 08:00:00" in file_client.get("/admin/").data
    finally:
        monkeypatch.undo()
        time.tzset()


# --- permissions ---

def test_regular_user_can_export_but_not_import(auth_client):
    current_admin().role = "user"
    _db.session.commit()

    for url in ("/export/csv", "/export/pdf", "/movements/export/csv", "/movements/export/pdf"):
        assert auth_client.get(url).status_code == 200, url
    assert auth_client.get("/import").status_code == 302

    assets_page = auth_client.get("/").get_data(as_text=True)
    assert "/export/csv" in assets_page and "/export/pdf" in assets_page
    assert 'href="/import"' not in assets_page
    movements_page = auth_client.get("/movements").get_data(as_text=True)
    assert "/movements/export/csv" in movements_page and "/movements/export/pdf" in movements_page
    assert "/movements/clear" not in movements_page


# --- spreadsheet formulas in CSV ---

@pytest.mark.parametrize("text", ["=1+1", "+1", "-1", "@SUM(A1)"])
def test_csv_exports_neutralize_formulas(auth_client, text):
    loc = add(Location(name=text))
    asset = make_asset(description=text, codigo_msp=text, location_id=loc.id)
    admin = current_admin()
    add(AssetMovement(asset_id=asset.id, user_id=admin.id, to_location_id=loc.id, notes=text))
    inspection = add(Inspection(user_id=admin.id))
    add(InspectionItem(inspection_id=inspection.id, asset_id=asset.id, notes=text))

    for url in ("/export/csv", "/movements/export/csv", "/inspections/export/csv", "/reports/export/full/csv"):
        rows = list(csv.reader(io.StringIO(auth_client.get(url).get_data(as_text=True))))
        assert "'" + text in rows[1], url
        assert text not in rows[1], url


def test_exported_csv_can_be_imported_unchanged(auth_client):
    make_asset(description="=1+1", codigo_msp="-5", color="'rojo'")
    exported = auth_client.get("/export/csv").data
    auth_client.post("/import", data={"file": (io.BytesIO(exported), "a.csv")})
    assets = Asset.query.all()
    assert len(assets) == 2
    assert {(a.description, a.codigo_msp, a.color) for a in assets} == {("=1+1", "-5", "'rojo'")}
