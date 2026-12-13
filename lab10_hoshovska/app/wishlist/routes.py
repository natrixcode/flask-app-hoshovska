from flask import Blueprint, render_template, redirect, url_for, flash, abort, jsonify, request
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Wishlist, Product

wishlist_bp = Blueprint("wishlist", __name__)

@wishlist_bp.route("/")
@login_required
def view():
    items = Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template("wishlist/view.html", items=items)

@wishlist_bp.route("/toggle/<int:product_id>", methods=["POST"])
@login_required
def toggle(product_id):
    product = Product.query.get_or_404(product_id)
    existing = Wishlist.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if existing:
        db.session.delete(existing)
        state = False
    else:
        db.session.add(Wishlist(user_id=current_user.id, product_id=product.id))
        state = True
    db.session.commit()

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": True, "added": state})

    flash("Додано в обране" if state else "Видалено з обраного", "info")
    return redirect(request.referrer or url_for("products.catalog"))
