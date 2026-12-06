import os
from dotenv import load_dotenv
from flask import (Flask, render_template, redirect, url_for, flash,
                   send_from_directory, abort)
from flask_login import (LoginManager, login_user, login_required,
                         logout_user, current_user)
from flask_wtf.csrf import CSRFProtect, CSRFError
from werkzeug.security import generate_password_hash, check_password_hash

from forms import RegisterForm, LoginForm
from models import db, User

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, 'outputs')

app = Flask(__name__, instance_relative_config=True)

secret = os.environ.get('SECRET_KEY')
if not secret:
    raise RuntimeError('SECRET_KEY is not set. Copy .env.example to .env and set a value.')
app.config['SECRET_KEY'] = secret
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

os.makedirs(app.instance_path, exist_ok=True)

csrf = CSRFProtect(app)          # protects every POST, including logout
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please sign in to access the research dashboard.'

with app.app_context():
    db.create_all()              # creates an empty account database for the evaluator


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route('/')
def home():
    return render_template('home.html', topic_id='REN-04',
                           title='Nacelle Thermal Regulation')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash('That email is already registered.')
            return redirect(url_for('register'))
        user = User(email=email, password=generate_password_hash(form.password.data))
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please sign in.')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.')
    return render_template('login.html', form=form)


@app.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return redirect(url_for('signed_out'))


@app.route('/signed-out')
def signed_out():                # public page: the session has already ended
    return render_template('signed_out.html')


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')


@app.route('/outputs/<path:filename>')
@login_required
def outputs(filename):           # protected access to graphs, animations, tables
    return send_from_directory(OUTPUT_DIR, filename)


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(CSRFError)
def csrf_error(e):
    flash('Your session expired or the form was invalid. Please try again.')
    return redirect(url_for('login'))


@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500


if __name__ == '__main__':
    app.run(debug=True)