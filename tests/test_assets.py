def test_list_assets(auth_client):
    response = auth_client.get("/")
    assert response.status_code == 200


def test_create_asset_form(auth_client):
    response = auth_client.get("/create")
    assert response.status_code == 200


def test_create_asset(auth_client, db):
    from app.models import Category, Location

    cat = Category(name="Test Cat")
    loc = Location(name="Test Loc")
    db.session.add_all([cat, loc])
    db.session.commit()

    response = auth_client.post("/create", data={
        "codigo_msp": "MSP001",
        "codigo_nacional": "NAC001",
        "description": "Test Asset",
        "color": "#FF0000",
        "status": "activo",
        "category_id": cat.id,
        "location_id": loc.id,
    }, follow_redirects=True)
    assert response.status_code == 200


def test_export_csv(auth_client):
    response = auth_client.get("/export/csv")
    assert response.status_code == 200
    assert response.content_type.startswith("text/csv")
