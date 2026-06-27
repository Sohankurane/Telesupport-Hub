"""Authentication routes: login, customer registration and logout."""
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models.user import ROLE_CUSTOMER, User
from routes import dashboard_for

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    """Send people to their dashboard, or to login if anonymous."""
    if current_user.is_authenticated:
        return redirect(url_for(dashboard_for(current_user)))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(dashboard_for(current_user)))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            flash("Email or password is incorrect.", "error")
            return render_template("login.html", email=email), 401
        if not user.is_active:
            flash("This account has been deactivated. Contact an administrator.", "error")
            return render_template("login.html", email=email), 403

        login_user(user)
        flash(f"Welcome back, {user.name.split()[0]}.", "success")
        # Honour ?next= but only for safe, local paths.
        next_url = request.args.get("next")
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for(dashboard_for(user)))

    return render_template("login.html", email="")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Self-service registration — customers only."""
    if current_user.is_authenticated:
        return redirect(url_for(dashboard_for(current_user)))

    form = {"name": "", "email": ""}
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        form = {"name": name, "email": email}

        errors = []
        if len(name) < 2:
            errors.append("Please enter your full name.")
        if "@" not in email or "." not in email:
            errors.append("Please enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with that email already exists.")

        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("register.html", form=form), 400

        user = User(name=name, email=email, role=ROLE_CUSTOMER)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created. Welcome to TeleSupport Hub.", "success")
        return redirect(url_for("customer.dashboard"))

    return render_template("register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))
