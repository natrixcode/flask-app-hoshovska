from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Cart, CartItem, Product
cart_bp = Blueprint("cart", __name__)

def get_or_create_cart(user):
    cart = Cart.query.filter_by(user_id=user.id).first()
    if not cart:
        cart = Cart(user_id=user.id); db.session.add(cart); db.session.commit()
    return cart

@cart_bp.route("/")
@login_required
def view():
    cart = get_or_create_cart(current_user)
    total = sum(float(i.product.price) * i.quantity for i in cart.items)
    return render_template("cart/view.html", cart=cart, total=total)

@cart_bp.route("/add/<int:product_id>", methods=["POST"])
@login_required
def add(product_id):
    product = Product.query.get_or_404(product_id)
    if product.stock <= 0:
        flash("Товар відсутній на складі", "warning"); return redirect(url_for("products.detail", slug=product.slug))
    cart = get_or_create_cart(current_user)
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).first()
    if item:
        if item.quantity >= product.stock:
            flash("У кошику вже максимальна доступна кількість цього товару.", "warning")
            return redirect(request.referrer or url_for("products.catalog"))
        item.quantity += 1
    else:
        item = CartItem(cart_id=cart.id, product_id=product.id, quantity=1)
        db.session.add(item)
    db.session.commit()
    flash(f"'{product.name}' додано до кошика", "success")
    return redirect(request.referrer or url_for("products.catalog"))

@cart_bp.route("/update/<int:item_id>", methods=["POST"])
@login_required
def update(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.cart.user_id != current_user.id: return abort(403)
    qty = request.form.get("quantity", type=int) or 1
    if qty <= 0:
        db.session.delete(item)
    elif qty > item.product.stock:
        flash(f"Доступно лише {item.product.stock} шт.", "warning")
        return redirect(url_for("cart.view"))
    else:
        item.quantity = qty
    db.session.commit()
    return redirect(url_for("cart.view"))

@cart_bp.route("/remove/<int:item_id>", methods=["POST"])
@login_required
def remove(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.cart.user_id != current_user.id: return abort(403)
    db.session.delete(item); db.session.commit()
    flash("Товар видалено", "info")
    return redirect(url_for("cart.view"))


@cart_bp.route("/ajax/add/<int:product_id>", methods=["POST"])
@login_required
def ajax_add(product_id):
    from flask import jsonify
    product = Product.query.get_or_404(product_id)
    if product.stock <= 0:
        return jsonify({"ok": False, "error": "Немає на складі"}), 400
    cart = get_or_create_cart(current_user)
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).first()
    if item:
        if item.quantity >= product.stock:
            return jsonify({"ok": False, "error": "Досягнуто максимальної кількості на складі"}), 400
        item.quantity += 1
    else: db.session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
    db.session.commit()
    total_qty = sum(i.quantity for i in cart.items)
    return jsonify({"ok": True, "cart_count": total_qty, "product": product.name}), 200


@cart_bp.route("/ajax/count")
@login_required
def ajax_count():
    from flask import jsonify
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    count = sum(i.quantity for i in cart.items) if cart else 0
    return jsonify({"cart_count": count})
