from flask import Blueprint, render_template, request, abort
from sqlalchemy import or_
from ..models import Product, Category
from ..extensions import db
products_bp = Blueprint("products", __name__)

@products_bp.route("/")
def catalog():
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "", type=str).strip()
    cat_slug = request.args.get("category", type=str)
    sort = request.args.get("sort", "new")
    query = Product.query.filter_by(is_active=True)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Product.name.ilike(like), Product.description_html.ilike(like)))
    if cat_slug:
        query = query.join(Category).filter(Category.slug == cat_slug)
    if sort == "price_asc": query = query.order_by(Product.price.asc())
    elif sort == "price_desc": query = query.order_by(Product.price.desc())
    else: query = query.order_by(Product.created_at.desc())
    pagination = query.paginate(page=page, per_page=9, error_out=False)
    categories = Category.query.order_by(Category.name).all()
    return render_template("products/catalog.html",
        pagination=pagination, products=pagination.items,
        categories=categories, q=q, current_cat=cat_slug, sort=sort)

@products_bp.route("/<slug>")
def detail(slug):
    product = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    related = (Product.query
        .filter(Product.category_id==product.category_id, Product.id!=product.id, Product.is_active.is_(True))
        .limit(4).all())
    return render_template("products/detail.html", product=product, related=related)


@products_bp.route("/<slug>/review", methods=["POST"])
def add_review(slug):
    from flask_login import current_user, login_required
    from flask import flash, redirect, url_for, request
    from ..models import Review
    from ..forms import ReviewForm
    product = Product.query.filter_by(slug=slug).first_or_404()
    if not current_user.is_authenticated:
        flash("Увійдіть, щоб залишити відгук", "warning")
        return redirect(url_for("auth.login", next=request.path))
    form = ReviewForm()
    if form.validate_on_submit():
        existing = Review.query.filter_by(user_id=current_user.id, product_id=product.id).first()
        if existing:
            existing.rating = form.rating.data
            existing.text = form.text.data
            flash("Відгук оновлено", "success")
        else:
            db.session.add(Review(user_id=current_user.id, product_id=product.id,
                                  rating=form.rating.data, text=form.text.data))
            flash("Дякуємо за відгук!", "success")
        db.session.commit()
    else:
        flash("Помилка у формі відгуку", "danger")
    return redirect(url_for("products.detail", slug=slug))
