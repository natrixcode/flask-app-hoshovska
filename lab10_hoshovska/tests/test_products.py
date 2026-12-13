import pytest
from app import create_app
from app.extensions import db
from app.models import Product, Category, User


@pytest.fixture
def app():
    app = create_app()
    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        WTF_CSRF_ENABLED=False,
    )
    with app.app_context():
        db.create_all()
        cat = Category(name="Test", slug="test")
        db.session.add(cat); db.session.flush()
        db.session.add(Product(name="iPhone", slug="iphone", price=999, stock=10, category_id=cat.id))
        db.session.add(Product(name="Samsung", slug="samsung", price=799, stock=5, category_id=cat.id))
        db.session.commit()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_catalog_loads(client):
    r = client.get("/products/")
    assert r.status_code == 200
    assert b"iPhone" in r.data


def test_search(client):
    r = client.get("/products/?q=iPhone")
    assert r.status_code == 200
    assert b"iPhone" in r.data
    assert b"Samsung" not in r.data


def test_product_detail(client):
    r = client.get("/products/iphone")
    assert r.status_code == 200
    assert b"999" in r.data


def test_404(client):
    r = client.get("/products/nonexistent")
    assert r.status_code == 404


def test_api_list(client):
    r = client.get("/api/products")
    assert r.status_code == 200
    data = r.get_json()
    assert len(data["items"]) == 2


def test_api_get(client):
    r = client.get("/api/products/1")
    assert r.status_code == 200
    assert r.get_json()["name"] == "iPhone"


def test_api_404(client):
    r = client.get("/api/products/999")
    assert r.status_code == 404


def test_api_create_requires_admin(client):
    r = client.post("/api/products", json={"name": "Pixel", "slug": "pixel", "price": 599})
    assert r.status_code in (302, 401)


def test_api_create_as_admin(client, app):
    with app.app_context():
        admin = User(username="admin", email="admin@example.com", is_admin=True)
        admin.set_password("StrongPass123")
        db.session.add(admin); db.session.commit()
    client.post("/auth/login", data={"email": "admin@example.com", "password": "StrongPass123"})
    r = client.post("/api/products", json={"name": "Pixel", "slug": "pixel", "price": 599})
    assert r.status_code == 201
    assert r.get_json()["name"] == "Pixel"


def test_api_create_validation_as_admin(client, app):
    with app.app_context():
        admin = User(username="admin", email="admin@example.com", is_admin=True)
        admin.set_password("StrongPass123")
        db.session.add(admin); db.session.commit()
    client.post("/auth/login", data={"email": "admin@example.com", "password": "StrongPass123"})
    r = client.post("/api/products", json={"name": "Broken"})
    assert r.status_code == 400
