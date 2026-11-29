import os
from flask import Flask, render_template_string, redirect, url_for, request, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Email, Length
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__, instance_relative_config=True)
app.config["SECRET_KEY"] = "soliva-tupm264154-profile-key"
os.makedirs(app.instance_path, exist_ok=True)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "profile.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB limit

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(120), nullable=False, default="Student")
    avatar = db.Column(db.String(255), nullable=True)


class RegisterForm(FlaskForm):
    email = StringField("Email", validators=[InputRequired(), Email()])
    display_name = StringField("Display Name", validators=[InputRequired(), Length(min=1, max=120)])
    password = PasswordField("Password", validators=[InputRequired(), Length(min=4)])
    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[InputRequired(), Email()])
    password = PasswordField("Password", validators=[InputRequired()])
    submit = SubmitField("Login")


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def is_allowed_image(file_storage):
    filename = file_storage.filename or ""
    if "." not in filename:
        return False, "File must have a valid extension (.jpg, .jpeg, or .png)."
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, "Invalid file extension. Only .jpg, .jpeg, and .png are allowed."
    mime = (file_storage.mimetype or "").lower()
    if mime not in ALLOWED_MIME_TYPES:
        return False, f"Invalid file MIME type ({mime}). Only JPEG and PNG images are allowed."
    return True, ""


BASE_HTML = """
<!doctype html>
<html>
<head><title>Profile Manager - Soliva (TUPM-26-4154)</title></head>
<body>
  <nav>
    {% if current_user.is_authenticated %}
      <span>{{ current_user.display_name }} ({{ current_user.email }})</span> |
      <a href="{{ url_for('profile') }}">Profile</a> |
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
            display_name=form.display_name.data.strip(),
            password=generate_password_hash(form.password.data),
        )
        db.session.add(user)
        db.session.commit()
        flash("Account created! Please log in.")
        return redirect(url_for("login"))
    return render_page(
        "<h2>Register</h2><form method='POST'>{{ form.hidden_tag() }}"
        "{{ form.email.label }} {{ form.email() }}<br>"
        "{{ form.display_name.label }} {{ form.display_name() }}<br>"
        "{{ form.password.label }} {{ form.password() }}<br>"
        "{{ form.submit() }}</form>",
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
            flash(f"Welcome back, {user.display_name}!")
            return redirect(url_for("profile"))
        flash("Invalid email or password.")
    return render_page(
        "<h2>Login</h2><form method='POST'>{{ form.hidden_tag() }}"
        "{{ form.email.label }} {{ form.email() }}<br>"
        "{{ form.password.label }} {{ form.password() }}<br>"
        "{{ form.submit() }}</form>",
        form=form,
    )


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.")
    return redirect(url_for("login"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        new_name = request.form.get("display_name", "").strip()
        if new_name:
            current_user.display_name = new_name

        uploaded_file = request.files.get("avatar")
        if uploaded_file and uploaded_file.filename:
            ok, reason = is_allowed_image(uploaded_file)
            if not ok:
                flash(reason)
                return redirect(url_for("profile"))

            safe_name = secure_filename(uploaded_file.filename)
            stored_name = f"user_{current_user.id}_{safe_name}"
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], stored_name)
            uploaded_file.save(save_path)
            current_user.avatar = stored_name
            flash("Profile picture updated!")

        db.session.commit()
        flash("Profile saved.")
        return redirect(url_for("profile"))

    inner = """
      <h2>User Profile</h2>
      {% if current_user.avatar %}
        <p><img src="{{ url_for('uploaded_file', filename=current_user.avatar) }}" alt="Avatar" width="140"></p>
      {% else %}
        <p><em>No profile picture uploaded yet.</em></p>
      {% endif %}
      <form method="POST" enctype="multipart/form-data">
        <label>Display Name:</label><br>
        <input type="text" name="display_name" value="{{ current_user.display_name }}" required><br><br>
        <label>Profile Image (.jpg, .jpeg, .png):</label><br>
        <input type="file" name="avatar" accept=".jpg,.jpeg,.png,image/jpeg,image/png"><br><br>
        <button type="submit">Save Profile</button>
      </form>
    """
    return render_page(inner)


@app.route("/uploads/<filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)