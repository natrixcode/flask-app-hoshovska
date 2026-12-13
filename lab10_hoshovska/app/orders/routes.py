from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from flask_mail import Message
from ..extensions import db, mail
from ..models import Cart, Order, OrderItem, Product
from ..forms import CheckoutForm

orders_bp = Blueprint("orders", __name__)

def send_order_email(order):
    try:
        msg = Message(
            subject=f"Замовлення #{order.id} прийнято",
            recipients=[order.user.email],
            body=f"Вітаємо, {order.user.username}!\nВаше замовлення #{order.id} на суму {order.total} грн прийнято.\nСтатус: {order.status}"
        )
        mail.send(msg)
    except Exception as e:
        current_app.logger.warning(f"Mail error: {e}")

@orders_bp.route("/checkout", methods=["GET","POST"])
@login_required
def checkout():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart or not cart.items:
        flash("Ваш кошик порожній. Додайте товари перед оформленням.", "warning")
        return redirect(url_for("products.catalog"))

    form = CheckoutForm()
    total = sum(float(i.product.price) * i.quantity for i in cart.items)

    if form.validate_on_submit():
        unavailable = [f"{i.product.name} (доступно {i.product.stock}, у кошику {i.quantity})"
                       for i in cart.items if i.quantity > i.product.stock or not i.product.is_active]
        if unavailable:
            flash("Неможливо оформити замовлення: " + "; ".join(unavailable), "danger")
            return redirect(url_for("cart.view"))
        order = Order(user_id=current_user.id, total=total, status="new")
        db.session.add(order); db.session.flush()
        for item in cart.items:
            db.session.add(OrderItem(order_id=order.id, product_id=item.product_id,
                                     quantity=item.quantity, price=item.product.price))
            item.product.stock = max(0, item.product.stock - item.quantity)
        for item in list(cart.items):
            db.session.delete(item)
        db.session.commit()
        send_order_email(order)
        flash(f"Замовлення #{order.id} успішно оформлено!", "success")
        return redirect(url_for("orders.history"))

    return render_template("orders/checkout.html", form=form, cart=cart, total=total)

@orders_bp.route("/history")
@login_required
def history():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("orders/history.html", orders=orders)
