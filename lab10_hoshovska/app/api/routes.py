from flask import Blueprint, jsonify, request
from ..extensions import db
from ..models import Product, Category
api_bp = Blueprint("api", __name__)

def product_to_dict(p):
    return {
        "id": p.id, "name": p.name, "slug": p.slug,
        "price": float(p.price), "stock": p.stock,
        "category": p.category.name if p.category else None,
        "image": p.image_filename,
        "is_active": p.is_active,
    }

@api_bp.route("/products", methods=["GET"])
def list_products():
    q = request.args.get("q", "").strip()
    query = Product.query.filter_by(is_active=True)
    if q: query = query.filter(Product.name.ilike(f"%{q}%"))
    page = request.args.get("page", 1, type=int)
    pag = query.paginate(page=page, per_page=20, error_out=False)
    return jsonify({
        "items": [product_to_dict(p) for p in pag.items],
        "total": pag.total, "page": pag.page, "pages": pag.pages,
    })

@api_bp.route("/products/<int:pid>", methods=["GET"])
def get_product(pid):
    p = Product.query.get(pid)
    if not p: return jsonify({"error": "not found"}), 404
    return jsonify(product_to_dict(p))

@api_bp.route("/products", methods=["POST"])
def create_product():
    data = request.get_json() or {}
    required = ["name", "slug", "price"]
    if not all(k in data for k in required):
        return jsonify({"error": "name, slug, price required"}), 400
    if Product.query.filter_by(slug=data["slug"]).first():
        return jsonify({"error": "slug exists"}), 400
    p = Product(name=data["name"], slug=data["slug"], price=data["price"],
                description_html=data.get("description_html", ""),
                stock=data.get("stock", 0))
    db.session.add(p); db.session.commit()
    return jsonify(product_to_dict(p)), 201

@api_bp.route("/products/<int:pid>", methods=["PUT"])
def update_product(pid):
    p = Product.query.get(pid)
    if not p: return jsonify({"error": "not found"}), 404
    data = request.get_json() or {}
    for k in ("name", "price", "stock", "description_html", "is_active"):
        if k in data: setattr(p, k, data[k])
    db.session.commit()
    return jsonify(product_to_dict(p))

@api_bp.route("/products/<int:pid>", methods=["DELETE"])
def delete_product(pid):
    p = Product.query.get(pid)
    if not p: return jsonify({"error": "not found"}), 404
    db.session.delete(p); db.session.commit()
    return jsonify({"ok": True}), 200

@api_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def api_cart_add(product_id):
    from flask_login import current_user
    from ..models import Cart, CartItem
    if not current_user.is_authenticated:
        return jsonify({"error": "auth required"}), 401
    p = Product.query.get_or_404(product_id)
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        cart = Cart(user_id=current_user.id); db.session.add(cart); db.session.commit()
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=p.id).first()
    if item: item.quantity += 1
    else: db.session.add(CartItem(cart_id=cart.id, product_id=p.id, quantity=1))
    db.session.commit()
    return jsonify({"ok": True, "cart_count": sum(i.quantity for i in cart.items)}), 200
