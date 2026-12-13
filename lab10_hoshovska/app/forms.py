from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DecimalField, IntegerField, SelectField, BooleanField
from wtforms.validators import DataRequired, EqualTo, Length, NumberRange, Optional, Regexp
from flask_ckeditor import CKEditorField

class RegisterForm(FlaskForm):
    username = StringField("Ім'я", validators=[DataRequired(), Length(3, 64)])
    email = StringField("Email", validators=[DataRequired(), Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", message="Введіть коректну email-адресу")])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(6, 128)])
    confirm = PasswordField("Підтвердіть", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Зареєструватися")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", message="Введіть коректну email-адресу")])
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
    address = TextAreaField("Адреса доставки", validators=[DataRequired(), Length(min=5, message="Адреса занадто коротка")])
    phone = StringField(
        "Телефон",
        validators=[
            DataRequired(message="Введіть номер телефону"),
            Regexp(
                r'^\+?[\d\s\(\)\-]{9,20}$',
                message="Номер може містити лише цифри, пробіли, дужки та знак '+'. Наприклад: +380 (99) 123-45-67"
            )
        ]
    )
    submit = SubmitField("Оформити замовлення")


class ReviewForm(FlaskForm):
    rating = SelectField("Оцінка", coerce=int, choices=[(5, "5 зірок"), (4, "4 зірки"), (3, "3 зірки"), (2, "2 зірки"), (1, "1 зірка")], validators=[DataRequired()])
    text = TextAreaField("Відгук", validators=[DataRequired(), Length(min=3, max=2000)])
