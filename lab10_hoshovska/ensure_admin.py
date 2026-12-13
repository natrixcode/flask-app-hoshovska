"""Створює або оновлює адміністратора."""
from getpass import getpass

from app import create_app
from app.extensions import db
from app.models import User

password = getpass("Введіть новий пароль адміністратора: ")

if len(password) < 8:
    raise SystemExit("Пароль має містити щонайменше 8 символів.")

app = create_app()

with app.app_context():
    db.create_all()

    admin = User.query.filter(
        (User.email == "admin@shop.local") |
        (User.username == "admin")
    ).first()

    if admin is None:
        admin = User(username="admin", email="admin@shop.local")
        db.session.add(admin)

    admin.username = "admin"
    admin.email = "admin@shop.local"
    admin.is_admin = True
    admin.set_password(password)

    db.session.commit()

    print("Обліковий запис адміністратора успішно налаштовано.")
