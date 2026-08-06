import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest
from app import create_app, db as _db, limiter


@pytest.fixture(scope="session")
def app():
    os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only-1234567890abcdef"
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ["FLASK_DEBUG"] = "true"

    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    limiter.enabled = False

    yield app


@pytest.fixture(scope="function")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture
def client(app, db):
    return app.test_client()


@pytest.fixture
def auth_client(client, db):
    from app.models import User
    from werkzeug.security import generate_password_hash

    user = User(
        username="testadmin",
        full_name="Test Admin",
        password_hash=generate_password_hash("testpass123"),
        role="admin",
    )
    db.session.add(user)
    db.session.commit()

    client.post("/login", data={"username": "testadmin", "password": "testpass123"})
    return client
