from app import create_app
from app.extensions import db
from app.models import User, Category

app = create_app()

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        a = User(username="admin", email="admin@shop.local", is_admin=True)
        a.set_password("admin123"); db.session.add(a)
    if not Category.query.first():
        for n, s in [("Електроніка","electronics"),("Одяг","clothes"),("Книги","books")]:
            db.session.add(Category(name=n, slug=s))
    db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
