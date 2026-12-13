import os, uuid
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from ..extensions import db
from ..models import Product, Category, Order, User
from ..forms import ProductForm, CategoryForm
admin_bp = Blueprint("admin", __name__)

def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*a, **kw)
    return wrapper

def save_image(file):
    if not file or file.filename == "": return None
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]: return None
    fname = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], fname))
    return fname

@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    stats = {
        "products": Product.query.count(),
        "orders": Order.query.count(),
        "users": User.query.count(),
        "categories": Category.query.count(),
    }
    return render_template("admin/dashboard.html", stats=stats)

@admin_bp.route("/products")
@login_required
@admin_required
def products():
    items = Product.query.order_by(Product.created_at.desc()).all()
    return render_template("admin/products.html", products=items)

@admin_bp.route("/products/new", methods=["GET","POST"])
@login_required
@admin_required
def product_new():
    form = ProductForm()
    form.category_id.choices = [(0, "—")] + [(c.id, c.name) for c in Category.query.all()]
    if form.validate_on_submit():
        p = Product(
            name=form.name.data, slug=form.slug.data,
            description_html=form.description_html.data,
            price=form.price.data, stock=form.stock.data or 0,
            category_id=form.category_id.data or None,
            is_active=form.is_active.data,
        )
        img = save_image(form.image.data)
        if img: p.image_filename = img
        db.session.add(p); db.session.commit()
        flash("Товар створено", "success"); return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html", form=form, title="Новий товар")

@admin_bp.route("/products/<int:pid>/edit", methods=["GET","POST"])
@login_required
@admin_required
def product_edit(pid):
    p = Product.query.get_or_404(pid)
    form = ProductForm(obj=p)
    form.category_id.choices = [(0, "—")] + [(c.id, c.name) for c in Category.query.all()]
    if form.validate_on_submit():
        p.name = form.name.data; p.slug = form.slug.data
        p.description_html = form.description_html.data
        p.price = form.price.data; p.stock = form.stock.data or 0
        p.category_id = form.category_id.data or None
        p.is_active = form.is_active.data
        img = save_image(form.image.data)
        if img: p.image_filename = img
        db.session.commit()
        flash("Оновлено", "success"); return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html", form=form, title="Редагувати товар")

@admin_bp.route("/products/<int:pid>/delete", methods=["POST"])
@login_required
@admin_required
def product_delete(pid):
    p = Product.query.get_or_404(pid)
    db.session.delete(p); db.session.commit()
    flash("Видалено", "info"); return redirect(url_for("admin.products"))

@admin_bp.route("/categories", methods=["GET","POST"])
@login_required
@admin_required
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        db.session.add(Category(name=form.name.data, slug=form.slug.data))
        db.session.commit(); flash("Категорію додано", "success")
        return redirect(url_for("admin.categories"))
    items = Category.query.order_by(Category.name).all()
    return render_template("admin/categories.html", categories=items, form=form)

@admin_bp.route("/categories/<int:cid>/delete", methods=["POST"])
@login_required
@admin_required
def category_delete(cid):
    c = Category.query.get_or_404(cid); db.session.delete(c); db.session.commit()
    return redirect(url_for("admin.categories"))

@admin_bp.route("/orders")
@login_required
@admin_required
def orders():
    items = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", orders=items)

@admin_bp.route("/orders/<int:oid>/status", methods=["POST"])
@login_required
@admin_required
def order_status(oid):
    o = Order.query.get_or_404(oid)
    new = request.form.get("status")
    if new in {"new","paid","shipped","done","cancelled"}:
        o.status = new; db.session.commit()
        flash(f"Статус #{o.id} → {new}", "success")
    return redirect(url_for("admin.orders"))
