from flask import Blueprint, render_template, request, abort, flash, redirect, url_for
from sqlalchemy import or_
from ..models import Product, Category, Review
from ..extensions import db
from ..forms import ReviewForm
from flask_login import current_user

products_bp = Blueprint("products", __name__)

@products_bp.route("/")
def catalog():
    page = max(request.args.get("page", 1, type=int), 1)
    q = request.args.get("q", "", type=str).strip()[:100]
    cat_slug = request.args.get("category", "", type=str)
    sort = request.args.get("sort", "new", type=str)
    availability = request.args.get("availability", "", type=str)
    min_price = request.args.get("min_price", "", type=str).strip()
    max_price = request.args.get("max_price", "", type=str).strip()
    query = Product.query.filter_by(is_active=True)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Product.name.ilike(like), Product.description_html.ilike(like)))
    if cat_slug:
        query = query.join(Category).filter(Category.slug == cat_slug)
    if availability == "in_stock":
        query = query.filter(Product.stock > 0)
    elif availability == "out_of_stock":
        query = query.filter(Product.stock <= 0)
    try:
        if min_price: query = query.filter(Product.price >= float(min_price))
        if max_price: query = query.filter(Product.price <= float(max_price))
    except ValueError:
        flash("Ціновий діапазон має містити числа.", "warning")
        min_price = max_price = ""
    if sort == "price_asc": query = query.order_by(Product.price.asc(), Product.id.desc())
    elif sort == "price_desc": query = query.order_by(Product.price.desc(), Product.id.desc())
    elif sort == "name": query = query.order_by(Product.name.asc())
    else: query = query.order_by(Product.created_at.desc(), Product.id.desc())
    per_page = 9
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    categories = Category.query.order_by(Category.name).all()
    return render_template("products/catalog.html", pagination=pagination, products=pagination.items,
        categories=categories, q=q, current_cat=cat_slug, sort=sort, availability=availability,
        min_price=min_price, max_price=max_price)

@products_bp.route("/<slug>")
def detail(slug):
    product = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    related = (Product.query.filter(Product.category_id == product.category_id, Product.id != product.id,
        Product.is_active.is_(True)).order_by(Product.created_at.desc()).limit(4).all()) if product.category_id else []
    review_form = ReviewForm()
    return render_template("products/detail.html", product=product, related=related, review_form=review_form)

@products_bp.route("/<slug>/review", methods=["POST"])
def add_review(slug):
    from flask import flash, redirect, url_for, request
    from flask_login import current_user
    from ..models import Review
    from ..forms import ReviewForm
    product = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    if not current_user.is_authenticated:
        flash("Щоб залишити відгук, увійдіть або створіть акаунт.", "warning")
        return redirect(url_for("auth.login", next=request.path))
    form = ReviewForm()
    if not form.validate_on_submit():
        flash("Перевірте оцінку та текст відгуку й спробуйте ще раз.", "danger")
        return redirect(url_for("products.detail", slug=slug))
    existing = Review.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if existing:
        existing.rating=form.rating.data
        existing.text=form.text.data
        existing.moderation_status="pending"
    else:
        db.session.add(Review(user_id=current_user.id, product_id=product.id,
            rating=form.rating.data, text=form.text.data, moderation_status="pending"))
    db.session.commit()
    flash("Дякуємо! Ваш відгук надіслано на модерацію. Після перевірки адміністратора він з’явиться на сторінці товару.", "info")
    return redirect(url_for("products.detail", slug=slug))
