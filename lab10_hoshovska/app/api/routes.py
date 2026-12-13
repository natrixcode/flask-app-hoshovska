from flask import Blueprint, jsonify, request, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Product, Category, Cart, CartItem
from functools import wraps
from decimal import Decimal, InvalidOperation

api_bp = Blueprint("api", __name__)

def admin_api_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            return jsonify({"error": "admin_required"}), 403
        return fn(*args, **kwargs)
    return wrapped

def product_to_dict(p):
    return {"id": p.id, "name": p.name, "slug": p.slug, "price": float(p.price),
            "stock": p.stock, "category": p.category.name if p.category else None,
            "image": p.image_filename, "is_active": p.is_active}

@api_bp.route("/products", methods=["GET"])
def list_products():
    q = request.args.get("q", "").strip()[:100]
    query = Product.query.filter_by(is_active=True)
    if q: query = query.filter(Product.name.ilike(f"%{q}%"))
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)
    pag = query.order_by(Product.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({"items": [product_to_dict(p) for p in pag.items], "total": pag.total,
                    "page": pag.page, "pages": pag.pages, "per_page": per_page})

@api_bp.route("/products/<int:pid>", methods=["GET"])
def get_product(pid):
    p = Product.query.filter_by(id=pid, is_active=True).first()
    if not p: return jsonify({"error": "not_found"}), 404
    return jsonify(product_to_dict(p))

@api_bp.route("/products", methods=["POST"])
@admin_api_required
def create_product():
    data = request.get_json(silent=True) or {}
    name, slug = str(data.get("name", "")).strip(), str(data.get("slug", "")).strip()
    if not (2 <= len(name) <= 200 and 2 <= len(slug) <= 220):
        return jsonify({"error": "valid_name_and_slug_required"}), 400
    if Product.query.filter_by(slug=slug).first(): return jsonify({"error": "slug_exists"}), 409
    try:
        price = Decimal(str(data.get("price")))
        stock = int(data.get("stock", 0))
        if not price.is_finite() or price < 0 or stock < 0: raise ValueError
    except (InvalidOperation, TypeError, ValueError):
        return jsonify({"error": "invalid_price_or_stock"}), 400
    p = Product(name=name, slug=slug, price=price, stock=stock,
                description_html=str(data.get("description_html", ""))[:20000])
    db.session.add(p); db.session.commit()
    return jsonify(product_to_dict(p)), 201

@api_bp.route("/products/<int:pid>", methods=["PUT"])
@admin_api_required
def update_product(pid):
    p = Product.query.get_or_404(pid)
    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data["name"]).strip()
        if not 2 <= len(name) <= 200: return jsonify({"error": "invalid_name"}), 400
        p.name = name
    if "price" in data:
        try:
            price = Decimal(str(data["price"]))
            if not price.is_finite() or price < 0: raise ValueError
            p.price = price
        except (InvalidOperation, TypeError, ValueError): return jsonify({"error": "invalid_price"}), 400
    if "stock" in data:
        try:
            stock = int(data["stock"])
            if stock < 0: raise ValueError
            p.stock = stock
        except (TypeError, ValueError): return jsonify({"error": "invalid_stock"}), 400
    if "description_html" in data: p.description_html = str(data["description_html"])[:20000]
    if "is_active" in data: p.is_active = bool(data["is_active"])
    db.session.commit()
    return jsonify(product_to_dict(p))

@api_bp.route("/products/<int:pid>", methods=["DELETE"])
@admin_api_required
def delete_product(pid):
    p = Product.query.get_or_404(pid)
    from ..models import Wishlist, Review
    CartItem.query.filter_by(product_id=p.id).delete()
    Wishlist.query.filter_by(product_id=p.id).delete()
    Review.query.filter_by(product_id=p.id).delete()
    db.session.delete(p); db.session.commit()
    return jsonify({"ok": True}), 200

@api_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def api_cart_add(product_id):
    p = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    if p.stock < 1: return jsonify({"error": "out_of_stock"}), 409
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart: cart = Cart(user_id=current_user.id); db.session.add(cart); db.session.flush()
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=p.id).first()
    if item and item.quantity >= p.stock: return jsonify({"error": "stock_limit"}), 409
    if item: item.quantity += 1
    else: db.session.add(CartItem(cart_id=cart.id, product_id=p.id, quantity=1))
    db.session.commit()
    return jsonify({"ok": True, "cart_count": sum(i.quantity for i in cart.items)}), 200
