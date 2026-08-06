from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import event

from app import db, login_manager


class Settings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    app_name = db.Column(db.String(100), nullable=False, default="Activos Fijos")
    logo_path = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<Settings {self.app_name}>"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user", index=True)

    def __repr__(self):
        return f"<User {self.username}>"

    def is_admin(self):
        return self.role == "admin"

    inspections = db.relationship("Inspection", backref="inspector", lazy=True)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255))
    assets = db.relationship("Asset", backref="category", lazy=True)

    def __repr__(self):
        return f"<Category {self.name}>"


class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.String(255))
    assets = db.relationship("Asset", backref="location", lazy=True)

    def __repr__(self):
        return f"<Location {self.name}>"


STATUSES = [
    ("activo", "Activo"),
    ("mantenimiento", "En Mantenimiento"),
    ("baja", "Dado de Baja"),
    ("robo", "Robado/Pérdida"),
]

STATUS_MAP = {s[0]: s[1] for s in STATUSES}


class Asset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codigo_interno = db.Column(db.String(50), unique=True, nullable=False, index=True)
    codigo_msp = db.Column(db.String(50), nullable=True, index=True)
    codigo_nacional = db.Column(db.String(50), nullable=True, index=True)
    description = db.Column(db.String(255), nullable=False)
    color = db.Column(db.String(50))
    status = db.Column(db.String(20), nullable=False, default="activo", index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=True, index=True)
    location_id = db.Column(db.Integer, db.ForeignKey("location.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self):
        return f"<Asset {self.codigo_interno}>"

    def get_status_label(self):
        return STATUS_MAP.get(self.status, self.status)

    inspection_items = db.relationship("InspectionItem", back_populates="asset", lazy=True, cascade="all, delete-orphan")


class AssetMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(db.Integer, db.ForeignKey("asset.id"), nullable=False, index=True)
    from_location_id = db.Column(db.Integer, db.ForeignKey("location.id"), nullable=True)
    to_location_id = db.Column(db.Integer, db.ForeignKey("location.id"), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    moved_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def __repr__(self):
        return f"<AssetMovement asset={self.asset_id} moved_at={self.moved_at}>"

    asset = db.relationship("Asset", backref=db.backref("movements", lazy=True, cascade="all, delete-orphan", order_by="AssetMovement.moved_at.desc()"))
    from_location = db.relationship("Location", foreign_keys=[from_location_id])
    to_location = db.relationship("Location", foreign_keys=[to_location_id])
    user = db.relationship("User")


INSPECTION_STATUSES = [
    ("pendiente", "Pendiente"),
    ("completada", "Completada"),
]

INSPECTION_STATUS_MAP = {s[0]: s[1] for s in INSPECTION_STATUSES}


class Inspection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    inspection_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), nullable=False, default="pendiente", index=True)
    general_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Inspection id={self.id} status={self.status}>"

    def get_status_label(self):
        return INSPECTION_STATUS_MAP.get(self.status, self.status)

    @property
    def total_items(self):
        return len(self.items)

    @property
    def verified_count(self):
        return sum(1 for item in self.items if item.location_verified)

    @property
    def pending_count(self):
        return sum(1 for item in self.items if not item.location_verified)


class InspectionItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.Integer, db.ForeignKey("inspection.id"), nullable=False)
    asset_id = db.Column(db.Integer, db.ForeignKey("asset.id"), nullable=False)
    location_verified = db.Column(db.Boolean, nullable=False, default=False)
    location_found_id = db.Column(db.Integer, db.ForeignKey("location.id"), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<InspectionItem inspection={self.inspection_id} asset={self.asset_id}>"

    inspection = db.relationship("Inspection", backref=db.backref("items", lazy=True, cascade="all, delete-orphan"))
    asset = db.relationship("Asset", back_populates="inspection_items")
    location_found = db.relationship("Location", foreign_keys=[location_found_id])


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    action = db.Column(db.String(50), nullable=False, index=True)
    resource = db.Column(db.String(50), nullable=False)
    resource_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def __repr__(self):
        return f"<AuditLog action={self.action} resource={self.resource}>"

    user = db.relationship("User")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
