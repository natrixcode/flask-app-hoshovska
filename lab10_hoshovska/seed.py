from app import create_app
from app.extensions import db
from app.models import Product, Category

app = create_app()

with app.app_context():
    print("Починаємо додавання товарів...")

    # Отримуємо або створюємо категорії
    cat_el = Category.query.filter_by(slug="electronics").first()
    if not cat_el:
        cat_el = Category(name="Електроніка", slug="electronics")
        db.session.add(cat_el)

    cat_cl = Category.query.filter_by(slug="clothes").first()
    if not cat_cl:
        cat_cl = Category(name="Одяг", slug="clothes")
        db.session.add(cat_cl)

    cat_bk = Category.query.filter_by(slug="books").first()
    if not cat_bk:
        cat_bk = Category(name="Книги", slug="books")
        db.session.add(cat_bk)

    db.session.commit()

    # Додаємо товари, якщо їх ще немає
    products_data = [
        {
            "name": "Смартфон iPhone 15",
            "slug": "iphone-15",
            "description_html": "<p>Потужний смартфон з камерою 48 Мп та процесором A16 Bionic.</p>",
            "price": 39999.00,
            "stock": 10,
            "category_id": cat_el.id
        },
        {
            "name": "Ноутбук MacBook Air M2",
            "slug": "macbook-air-m2",
            "description_html": "<p>Легкий та продуктивний ноутбук для роботи та навчання.</p>",
            "price": 45000.00,
            "stock": 5,
            "category_id": cat_el.id
        },
        {
            "name": "Навушники AirPods Pro",
            "slug": "airpods-pro",
            "description_html": "<p>Бездротові навушники з активним шумозаглушенням.</p>",
            "price": 9500.00,
            "stock": 20,
            "category_id": cat_el.id
        },
        {
            "name": "Футболка Basic White",
            "slug": "tshirt-white",
            "description_html": "<p>100% бавовна, класичний крій.</p>",
            "price": 650.00,
            "stock": 50,
            "category_id": cat_cl.id
        },
        {
            "name": "Джинси Slim Fit",
            "slug": "jeans-slim",
            "description_html": "<p>Стильні сині джинси.</p>",
            "price": 1800.00,
            "stock": 30,
            "category_id": cat_cl.id
        },
        {
            "name": "Книга 'Чистий код'",
            "slug": "clean-code",
            "description_html": "<p>Роберт Мартін. Класика програмування.</p>",
            "price": 850.00,
            "stock": 15,
            "category_id": cat_bk.id
        },
        {
            "name": "Книга 'Гаррі Поттер'",
            "slug": "harry-potter",
            "description_html": "<p>Дж. К. Роулінг. Перша частина.</p>",
            "price": 450.00,
            "stock": 100,
            "category_id": cat_bk.id
        }
    ]

    added_count = 0
    for p_data in products_data:
        if not Product.query.filter_by(slug=p_data["slug"]).first():
            p = Product(**p_data)
            db.session.add(p)
            added_count += 1

    db.session.commit()
    print(f"✅ Успішно додано {added_count} товарів у базу даних!")
