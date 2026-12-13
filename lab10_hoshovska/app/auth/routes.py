from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from ..extensions import db
from ..models import User
from ..forms import RegisterForm, LoginForm
auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET","POST"])
def register():
    if current_user.is_authenticated: return redirect(url_for("products.catalog"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter((User.email==form.email.data)|(User.username==form.username.data)).first():
            flash("Користувач вже існує", "danger"); return render_template("auth/register.html", form=form)
        u = User(username=form.username.data, email=form.email.data)
        u.set_password(form.password.data)
        db.session.add(u); db.session.commit()
        flash("Реєстрація успішна. Увійдіть.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)

@auth_bp.route("/login", methods=["GET","POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("products.catalog"))
    form = LoginForm()
    if form.validate_on_submit():
        u = User.query.filter_by(email=form.email.data).first()
        if u and u.is_active and u.check_password(form.password.data):
            login_user(u); flash(f"Вітаємо, {u.username}!", "success")
            nxt = request.args.get("next")
            return redirect(nxt or url_for("products.catalog"))
        flash("Невірний email або пароль.", "danger")
    return render_template("auth/login.html", form=form)

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user(); flash("Ви вийшли", "info")
    return redirect(url_for("products.catalog"))
