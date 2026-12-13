import os
from flask import Flask, jsonify, redirect, request, url_for
from dotenv import load_dotenv
from .extensions import db, migrate, login_manager, mail, ckeditor

load_dotenv()

def create_app(config_object="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads", "products")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app); migrate.init_app(app, db); login_manager.init_app(app)

    # AJAX отримує JSON 401, звичайні запити — redirect на сторінку входу.
    @login_manager.unauthorized_handler
    def _shop_unauthorized_handler():
        login_url = url_for("auth.login", next=request.url)
        wants_json = (request.is_json
                      or request.headers.get("X-Requested-With") == "XMLHttpRequest"
                      or "application/json" in request.headers.get("Accept", ""))
        if wants_json:
            return jsonify({"ok": False, "error": "authentication_required",
                            "message": "Увійдіть в акаунт, щоб продовжити.",
                            "login_url": login_url}), 401
        return redirect(login_url)

    mail.init_app(app); ckeditor.init_app(app)

    from .main.routes import main_bp
    from .auth.routes import auth_bp
    from .products.routes import products_bp
    from .cart.routes import cart_bp
    from .orders.routes import orders_bp
    from .admin_panel.routes import admin_bp
    from .api.routes import api_bp
    from .wishlist.routes import wishlist_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(products_bp, url_prefix="/products")
    app.register_blueprint(cart_bp, url_prefix="/cart")
    app.register_blueprint(orders_bp, url_prefix="/orders")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(wishlist_bp, url_prefix="/wishlist")

    @app.context_processor
    def inject_globals():
        from flask_login import current_user
        from .models import Cart, Wishlist
        from flask_wtf.csrf import generate_csrf  # Додаємо генерацію токена

        count = 0
        wishlist_ids = []
        if current_user.is_authenticated:
            cart = Cart.query.filter_by(user_id=current_user.id).first()
            if cart: count = sum(i.quantity for i in cart.items)
            wishlist_ids = [w.product_id for w in Wishlist.query.filter_by(user_id=current_user.id).all()]

        from datetime import datetime
        return {
            "now_year": datetime.now().year,
            "cart_count": count,
            "wishlist_ids": wishlist_ids,
            "csrf_token": generate_csrf  # Тепер csrf_token() буде доступний у ВСІХ шаблонах
        }
    return app
