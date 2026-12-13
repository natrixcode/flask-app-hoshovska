import os, uuid, csv, io
from datetime import datetime, timedelta
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, current_app, Response
from flask_login import login_required, current_user
from sqlalchemy import or_
from ..extensions import db
from ..models import Product, Category, Order, User, Review, Wishlist, CartItem, OrderItem, OrderStatusHistory
from ..forms import ProductForm, CategoryForm

admin_bp = Blueprint("admin", __name__)
STATUSES = ("new", "paid", "shipped", "done", "cancelled")
LABELS = {"new":"Нове","paid":"Оплачене","shipped":"Відправлене","done":"Виконане","cancelled":"Скасоване"}

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin: abort(403)
        return f(*args, **kwargs)
    return wrapper

def save_image(file):
    if not file or not file.filename: return None
    ext=file.filename.rsplit(".",1)[-1].lower()
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]: return None
    name=f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"],name))
    return name

@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    today=datetime.utcnow().date()
    month=datetime(today.year,today.month,1)
    orders=Order.query.all()
    paid=[o for o in orders if o.status in ("paid","shipped","done")]
    daily=[]
    for n in range(6,-1,-1):
        d=today-timedelta(days=n)
        val=sum(float(o.total or 0) for o in paid if o.created_at and o.created_at.date()==d)
        daily.append({"label":d.strftime("%d.%m"),"value":val})
    mx=max([x["value"] for x in daily]+[1])
    for x in daily: x["height"]=max(5,int(x["value"]/mx*100))
    stats={"products":Product.query.count(),"active_products":Product.query.filter_by(is_active=True).count(),
      "orders":len(orders),"users":User.query.count(),"active_users":User.query.filter_by(is_active=True).count(),
      "categories":Category.query.count(),"revenue":sum(float(o.total or 0) for o in paid),
      "month_revenue":sum(float(o.total or 0) for o in paid if o.created_at and o.created_at>=month),
      "new_orders":Order.query.filter_by(status="new").count(),"cancelled_orders":Order.query.filter_by(status="cancelled").count()}
    recent=Order.query.order_by(Order.created_at.desc()).limit(7).all()
    return render_template("admin/dashboard.html",stats=stats,recent_orders=recent,daily=daily)

@admin_bp.route("/products")
@login_required
@admin_required
def products():
    q=request.args.get("q","").strip()
    query=Product.query
    if q: query=query.filter(Product.name.ilike(f"%{q}%"))
    return render_template("admin/products.html",products=query.order_by(Product.created_at.desc()).all(),q=q)

@admin_bp.route("/products/new",methods=["GET","POST"])
@login_required
@admin_required
def product_new():
    form=ProductForm()
    form.category_id.choices=[(0,"— Без категорії —")]+[(c.id,c.name) for c in Category.query.order_by(Category.name)]
    if form.validate_on_submit():
        p=Product(name=form.name.data,slug=form.slug.data,description_html=form.description_html.data or "",price=form.price.data,stock=form.stock.data or 0,category_id=form.category_id.data or None,is_active=form.is_active.data)
        img=save_image(form.image.data)
        if img:p.image_filename=img
        db.session.add(p);db.session.commit();flash(f"Товар «{p.name}» створено","success")
        return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html",form=form,title="Новий товар")

@admin_bp.route("/products/<int:pid>/edit",methods=["GET","POST"])
@login_required
@admin_required
def product_edit(pid):
    p=Product.query.get_or_404(pid);form=ProductForm(obj=p)
    form.category_id.choices=[(0,"— Без категорії —")]+[(c.id,c.name) for c in Category.query.order_by(Category.name)]
    if form.validate_on_submit():
        p.name=form.name.data;p.slug=form.slug.data;p.description_html=form.description_html.data or ""
        p.price=form.price.data;p.stock=form.stock.data or 0;p.category_id=form.category_id.data or None;p.is_active=form.is_active.data
        img=save_image(form.image.data)
        if img:p.image_filename=img
        db.session.commit();flash("Товар оновлено","success");return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html",form=form,title=f"Редагувати: {p.name}")

@admin_bp.route("/products/<int:pid>/delete",methods=["POST"])
@login_required
@admin_required
def product_delete(pid):
    p=Product.query.get_or_404(pid)
    used=OrderItem.query.filter_by(product_id=p.id).count()>0
    CartItem.query.filter_by(product_id=p.id).delete(synchronize_session=False)
    Wishlist.query.filter_by(product_id=p.id).delete(synchronize_session=False)
    if used:
        p.is_active=False
        db.session.commit()
        flash(f"«{p.name}» архівовано: товар присутній в історії замовлень. Історію збережено.","warning")
    else:
        Review.query.filter_by(product_id=p.id).delete(synchronize_session=False)
        db.session.delete(p);db.session.commit();flash(f"Товар «{p.name}» видалено","success")
    return redirect(url_for("admin.products"))

@admin_bp.route("/products/<int:pid>/toggle",methods=["POST"])
@login_required
@admin_required
def product_toggle(pid):
    p=Product.query.get_or_404(pid);p.is_active=not p.is_active;db.session.commit()
    flash("Статус товару оновлено","success");return redirect(url_for("admin.products"))

@admin_bp.route("/categories",methods=["GET","POST"])
@login_required
@admin_required
def categories():
    form=CategoryForm()
    if form.validate_on_submit():
        if Category.query.filter_by(slug=form.slug.data).first():flash("Категорія з таким slug вже існує","danger")
        else:
            db.session.add(Category(name=form.name.data,slug=form.slug.data));db.session.commit()
            flash("Категорію додано","success");return redirect(url_for("admin.categories"))
    return render_template("admin/categories.html",categories=Category.query.order_by(Category.name).all(),form=form)

@admin_bp.route("/categories/<int:cid>/delete",methods=["POST"])
@login_required
@admin_required
def category_delete(cid):
    c=Category.query.get_or_404(cid);Product.query.filter_by(category_id=c.id).update({"category_id":None})
    db.session.delete(c);db.session.commit();flash("Категорію видалено","info");return redirect(url_for("admin.categories"))

@admin_bp.route("/orders")
@login_required
@admin_required
def orders():
    q=request.args.get("q","").strip();status=request.args.get("status","")
    query=Order.query.join(User)
    if q:query=query.filter(or_(User.username.ilike(f"%{q}%"),User.email.ilike(f"%{q}%"),Order.id==(int(q) if q.isdigit() else -1)))
    if status in STATUSES:query=query.filter(Order.status==status)
    return render_template("admin/orders.html",orders=query.order_by(Order.created_at.desc()).all(),q=q,status=status,status_labels=LABELS)

@admin_bp.route("/orders/<int:oid>")
@login_required
@admin_required
def order_detail(oid):
    o=Order.query.get_or_404(oid)
    history=o.status_history.order_by(OrderStatusHistory.created_at.desc()).all()
    return render_template("admin/order_detail.html",order=o,history=history,status_labels=LABELS)

@admin_bp.route("/orders/<int:oid>/status",methods=["POST"])
@login_required
@admin_required
def order_status(oid):
    o=Order.query.get_or_404(oid);new=request.form.get("status","");old=o.status
    if new not in STATUSES:flash("Невідомий статус","danger")
    elif new==old:flash("Статус не змінився","info")
    else:
        # Checkout deducts stock. Cancellation restores it once; reopening deducts after availability check.
        if new=="cancelled" and old!="cancelled":
            for line in o.items:
                if line.product:line.product.stock=(line.product.stock or 0)+line.quantity
        elif old=="cancelled" and new!="cancelled":
            if any((not line.product) or line.product.stock<line.quantity for line in o.items):
                flash("Недостатньо залишків для повторної активації замовлення","danger")
                return redirect(request.referrer or url_for("admin.orders"))
            for line in o.items:line.product.stock-=line.quantity
        o.status=new
        db.session.add(OrderStatusHistory(order_id=o.id,old_status=old,new_status=new,changed_by_id=current_user.id,note=request.form.get("note","")[:255]))
        db.session.commit();flash(f"Статус замовлення #{o.id} оновлено. Склад синхронізовано.","success")
    return redirect(request.referrer or url_for("admin.orders"))

@admin_bp.route("/orders/<int:oid>/delete",methods=["POST"])
@login_required
@admin_required
def order_delete(oid):
    o=Order.query.get_or_404(oid);num=o.id
    db.session.delete(o);db.session.commit()
    flash(f"Замовлення #{num} видалено. Для повернення товарів на склад спочатку змініть статус на «Скасоване».","info")
    return redirect(url_for("admin.orders"))

@admin_bp.route("/users")
@login_required
@admin_required
def users():
    q=request.args.get("q","").strip();query=User.query
    if q:query=query.filter(or_(User.username.ilike(f"%{q}%"),User.email.ilike(f"%{q}%")))
    return render_template("admin/users.html",users=query.order_by(User.created_at.desc()).all(),q=q)

@admin_bp.route("/users/<int:uid>")
@login_required
@admin_required
def user_detail(uid):
    person=User.query.get_or_404(uid)
    orders=Order.query.filter_by(user_id=uid).order_by(Order.created_at.desc()).all()
    return render_template("admin/user_detail.html",person=person,orders=orders,status_labels=LABELS)

@admin_bp.route("/users/<int:uid>/toggle",methods=["POST"])
@login_required
@admin_required
def user_toggle(uid):
    u=User.query.get_or_404(uid)
    if u.id==current_user.id or u.is_admin:flash("Не можна блокувати поточний або адміністративний акаунт.","danger")
    else:
        u.is_active=not u.is_active;db.session.commit()
        flash(f"Акаунт {'розблоковано' if u.is_active else 'заблоковано'}.","success")
    return redirect(request.referrer or url_for("admin.users"))

@admin_bp.route("/users/<int:uid>/role",methods=["POST"])
@login_required
@admin_required
def user_role(uid):
    u=User.query.get_or_404(uid)
    if u.id==current_user.id:flash("Не можна змінити власну роль.","danger")
    else:
        u.is_admin=request.form.get("is_admin")=="1";db.session.commit();flash("Роль оновлено.","success")
    return redirect(url_for("admin.users"))

@admin_bp.route("/users/<int:uid>/delete", methods=["POST"])
@login_required
@admin_required
def user_delete(uid):
    person=User.query.get_or_404(uid)
    if person.id==current_user.id or person.is_admin:
        flash("Не можна видалити власний або адміністративний акаунт.", "danger")
        return redirect(url_for("admin.users"))
    Wishlist.query.filter_by(user_id=person.id).delete(synchronize_session=False)
    username=person.username
    # Relationships configured with delete-orphan remove orders, reviews and cart with the user.
    db.session.delete(person); db.session.commit()
    flash(f"Акаунт «{username}» та пов’язані дані видалено.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.route("/reports/export.csv")
@login_required
@admin_required
def export_report():
    out=io.StringIO();w=csv.writer(out)
    w.writerow(["ID","Клієнт","Email","Дата","Статус","Сума, грн"])
    for o in Order.query.join(User).order_by(Order.created_at.desc()).all():
        w.writerow([o.id,o.user.username,o.user.email,o.created_at.strftime("%Y-%m-%d %H:%M"),o.status,str(o.total)])
    res=Response("\\ufeff"+out.getvalue(),mimetype="text/csv; charset=utf-8")
    res.headers["Content-Disposition"]="attachment; filename=shop_orders_report.csv"
    return res


# ===== REVIEW MODERATION =====
@admin_bp.route("/reviews")
@login_required
@admin_required
def review_moderation():
    state=request.args.get("state", "pending")
    if state not in ("pending", "approved", "rejected"): state="pending"
    reviews=Review.query.filter_by(moderation_status=state).order_by(Review.created_at.desc()).all()
    return render_template("admin/reviews.html", reviews=reviews, state=state)

@admin_bp.route("/reviews/<int:rid>/moderate", methods=["POST"])
@login_required
@admin_required
def review_moderate(rid):
    review=Review.query.get_or_404(rid)
    decision=request.form.get("decision")
    if decision not in ("approved", "rejected"):
        flash("Невідома дія модерації.", "danger")
    else:
        review.moderation_status=decision; db.session.commit()
        flash("Відгук схвалено та опубліковано." if decision=="approved" else "Відгук відхилено. Він видимий лише автору.", "success" if decision=="approved" else "warning")
    return redirect(url_for("admin.review_moderation", state=request.args.get("state", "pending")))

@admin_bp.route("/reviews/<int:rid>/delete", methods=["POST"])
@login_required
@admin_required
def review_delete(rid):
    review=Review.query.get_or_404(rid); db.session.delete(review); db.session.commit()
    flash("Відгук остаточно видалено.", "success")
    return redirect(url_for("admin.review_moderation", state=request.args.get("state", "pending")))
