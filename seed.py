from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import Category, Location, User


def seed():
    app = create_app()
    with app.app_context():
        if User.query.first():
            print("Database already seeded.")
            return

        admin = User(
            username="admin",
            full_name="Administrador",
            password_hash=generate_password_hash("admin123"),
            role="admin",
        )
        user = User(
            username="user",
            full_name="Usuario General",
            password_hash=generate_password_hash("user123"),
            role="user",
        )
        db.session.add_all([admin, user])

        categories = [
            Category(name="Computadoras", description="Laptops, PCs de escritorio"),
            Category(name="Mobiliario", description="Escritorios, sillas, archiveros"),
            Category(name="Equipos de Red", description="Routers, switches, access points"),
            Category(name="Impresoras", description="Impresoras, escaneres"),
            Category(name="Herramientas", description="Herramientas manuales y electricas"),
        ]
        db.session.add_all(categories)

        locations = [
            Location(name="Oficina Principal", description="Planta baja - Area administrativa"),
            Location(name="Almacen", description="Bodega central"),
            Location(name="Sala de Reuniones", description="Piso 2"),
            Location(name="Area de Produccion", description="Planta alta"),
        ]
        db.session.add_all(locations)

        db.session.commit()
        print("Database seeded successfully!")
        print("Admin user: admin / admin123")
        print("Regular user: user / user123")


if __name__ == "__main__":
    seed()
