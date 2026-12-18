"""Sign up, log in, log out."""
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_required, login_user, logout_user

from . import db
from .models import User

bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        adult = request.form.get("adult") == "yes"

        errors = []
        if not name or len(name) > 80:
            errors.append(_("Please enter your name."))
        if not EMAIL_RE.match(email):
            errors.append(_("Please enter a valid email."))
        if len(password) < 8:
            errors.append(_("Your password needs at least 8 characters."))
        if not adult:
            errors.append(_("Swim Buddy is for adults (18+) only."))
        if not errors and db.session.query(User).filter_by(email=email).first():
            errors.append(_("That email already has an account. Try logging in."))

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("register.html", name=name, email=email), 400

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash(_("Welcome! Fill in your profile so we can find your buddies."), "ok")
        return redirect(url_for("main.profile"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = db.session.query(User).filter_by(email=email).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user, remember=True)
            return redirect(url_for("main.home"))
        flash(_("Wrong email or password."), "error")
        return render_template("login.html", email=email), 401
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.home"))
