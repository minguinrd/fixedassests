from app import db
from app.models import Settings


def get_or_create_settings():
    settings = Settings.query.first()
    if not settings:
        settings = Settings(app_name="Activos Fijos")
        db.session.add(settings)
        db.session.commit()
    return settings
