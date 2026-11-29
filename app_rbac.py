import os
from flask import Flask, render_template_string, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField
from wtforms.validators import InputRequired, Email, Length
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, instance_relative_config=True)
app.config["SECRET_KEY"] = "soliva-tupm264154-rbac-key"
os.makedirs(app.instance_path, exist_ok=True)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "rbac.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="viewer")


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)


class RegisterForm(FlaskForm):
    email = StringField("Email", validators=[InputRequired(), Email()])
    password = PasswordField("Password", validators=[InputRequired(), Length(min=4)])
    role = SelectField("Role", choices=[("viewer", "Viewer"), ("admin", "Admin")])
    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[InputRequired(), Email()])
    password = PasswordField("Password", validators=[InputRequired()])
    submit = SubmitField("Login")


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


BASE_HTML = """
<!doctype html>
<html>
<head><title>RBAC Student System - Soliva (TUPM-26-4154)</title></head>
<body>
  <nav>
    {% if current_user.is_authenticated %}
      <span>Logged in as: {{ current_user.email }} ({{ current_user.role }})</span> |
      <a href="{{ url_for('students') }}">Students</a> |
      <a href="{{ url_for('logout') }}">Logout</a>
    {% else %}
      <a href="{{ url_for('login') }}">Login</a> |
      <a href="{{ url_for('register') }}">Register</a>
    {% endif %}
  </nav>
  {% with messages = get_flashed_messages() %}
    {% for msg in messages %}<p><strong>{{ msg }}</strong></p>{% endfor %}
  {% endwith %}
  <!-- CONTENT -->
</body>
</html>
"""


def render_page(inner_html, **context):
    full_tpl = BASE_HTML.replace("<!-- CONTENT -->", inner_html)
    return render_template_string(full_tpl, **context)


@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Email already registered.")
            return redirect(url_for("register"))
        user = User(
            email=form.email.data,
            password=generate_password_hash(form.password.data),
            role=form.role.data,
        )
        db.session.add(user)
        db.session.commit()
        flash(f"Registered as {user.role}. Please log in.")
        return redirect(url_for("login"))
    return render_page(
        "<h2>Register</h2><form method='POST'>{{ form.hidden_tag() }}{{ form.email.label }} {{ form.email() }}<br>{{ form.password.label }} {{ form.password() }}<br>{{ form.role.label }} {{ form.role() }}<br>{{ form.submit() }}</form>",
        form=form,
    )


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash(f"Welcome, {user.email}! Role: {user.role}")
            return redirect(url_for("students"))
        flash("Invalid email or password.")
    return render_page(
        "<h2>Login</h2><form method='POST'>{{ form.hidden_tag() }}{{ form.email.label }} {{ form.email() }}<br>{{ form.password.label }} {{ form.password() }}<br>{{ form.submit() }}</form>",
        form=form,
    )


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.")
    return redirect(url_for("login"))


@app.route("/students")
@login_required
def students():
    all_students = Student.query.order_by(Student.id).all()
    tpl = """
      <h2>Students ({{ current_user.role|capitalize }} View)</h2>
      {% if current_user.role == 'admin' %}
        <form method="POST" action="{{ url_for('add_student') }}">
          <input type="text" name="name" placeholder="Full Name" required>
          <input type="email" name="email" placeholder="Email" required>
          <button type="submit">Add Student</button>
        </form>
      {% else %}
        <p>Read-only access: Only admins can add or delete students.</p>
      {% endif %}
      <ul>
        {% for s in students %}
          <li>
            {{ s.full_name }} ({{ s.email }})
            {% if current_user.role == 'admin' %}
              <a href="{{ url_for('delete_student', id=s.id) }}">Delete</a>
            {% endif %}
          </li>
        {% endfor %}
      </ul>
    """
    return render_page(tpl, students=all_students)


@app.route("/add-student", methods=["POST"])
@login_required
def add_student():
    if current_user.role != "admin":
        flash("Permission denied: Admins only.")
        return redirect(url_for("students"))
    student = Student(full_name=request.form["name"], email=request.form["email"])
    db.session.add(student)
    db.session.commit()
    flash("Student added.")
    return redirect(url_for("students"))


@app.route("/delete-student/<int:id>")
@login_required
def delete_student(id):
    if current_user.role != "admin":
        flash("Permission denied: Admins only.")
        return redirect(url_for("students"))
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted.")
    return redirect(url_for("students"))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)