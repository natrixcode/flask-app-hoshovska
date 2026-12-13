from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DecimalField, IntegerField, SelectField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional
from flask_ckeditor import CKEditorField

class RegisterForm(FlaskForm):
    username = StringField("Ім'я", validators=[DataRequired(), Length(3, 64)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(6, 128)])
    confirm = PasswordField("Підтвердіть", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Зареєструватися")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired()])
    submit = SubmitField("Увійти")

class ProductForm(FlaskForm):
    name = StringField("Назва", validators=[DataRequired(), Length(2, 200)])
    slug = StringField("Slug", validators=[DataRequired(), Length(2, 220)])
    description_html = CKEditorField("Опис")
    price = DecimalField("Ціна", validators=[DataRequired(), NumberRange(min=0)])
    stock = IntegerField("Залишок", validators=[Optional(), NumberRange(min=0)])
    category_id = SelectField("Категорія", coerce=int, validators=[Optional()])
    image = FileField("Зображення", validators=[FileAllowed(["png", "jpg", "jpeg", "gif", "webp"])])
    is_active = BooleanField("Активний", default=True)
    submit = SubmitField("Зберегти")

class CategoryForm(FlaskForm):
    name = StringField("Назва", validators=[DataRequired(), Length(2, 100)])
    slug = StringField("Slug", validators=[DataRequired(), Length(2, 120)])
    submit = SubmitField("Зберегти")

class CheckoutForm(FlaskForm):
    address = TextAreaField("Адреса доставки", validators=[DataRequired()])
    phone = StringField("Телефон", validators=[DataRequired(), Length(9, 20)])
    submit = SubmitField("Оформити замовлення")


class ReviewForm(FlaskForm):
    rating = SelectField("Оцінка", choices=[(str(i), str(i)) for i in range(5, 0, -1)], coerce=int, validators=[DataRequired()])
    text = TextAreaField("Відгук", validators=[DataRequired(), Length(3, 1000)])
    submit = SubmitField("Залишити відгук")
