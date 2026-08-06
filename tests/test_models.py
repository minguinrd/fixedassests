def test_models_repr(db):
    from app.models import User, Category, Location, Asset, Settings

    user = User(username="test", full_name="Test", password_hash="hash", role="user")
    db.session.add(user)
    db.session.commit()

    assert "test" in repr(user)

    cat = Category(name="Cat1")
    db.session.add(cat)
    db.session.commit()

    assert "Cat1" in repr(cat)

    loc = Location(name="Loc1")
    db.session.add(loc)
    db.session.commit()

    assert "Loc1" in repr(loc)


def test_asset_status_label(db):
    from app.models import Asset, STATUS_MAP

    asset = Asset(codigo_interno="FA-TEST001", description="Test", status="activo")
    db.session.add(asset)
    db.session.commit()

    assert asset.get_status_label() == STATUS_MAP["activo"]
