from app import create_app
from app.extensions import db
from app.models import Category

app = create_app()

with app.app_context():
    db.create_all()

    if not Category.query.first():
        for name, slug in [
            ("Електроніка", "electronics"),
            ("Одяг", "clothes"),
            ("Книги", "books"),
        ]:
            db.session.add(Category(name=name, slug=slug))

        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
