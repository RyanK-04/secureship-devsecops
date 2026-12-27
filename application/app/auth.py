from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import login_user, logout_user, current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.extensions import db, limiter
from app.forms import RegistrationForm, LoginForm
from app.models import User

auth = Blueprint("auth", __name__, url_prefix="/auth")


@auth.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per hour", methods=["POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegistrationForm()

    if form.validate_on_submit():

        # Normalize user input before checking or storing it.
        username = form.username.data.strip().lower()
        email = form.email.data.strip().lower()

        existing_user = db.session.execute(
            db.select(User).where(
                or_(
                    db.func.lower(User.username) == username,
                    db.func.lower(User.email) == email
                )
            )
        ).scalar_one_or_none()

        if existing_user:
            flash(
                "Username or email is already registered.",
                "danger"
            )
            return render_template("auth/register.html", form=form)

        user = User(
            username=username,
            email=email
        )

        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()

            flash(
                "Username or email is already registered.",
                "danger"
            )

            return render_template("auth/register.html", form=form)

        flash(
            "Registration successful. You can now log in.",
            "success"
        )

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()

    if form.validate_on_submit():

        username = form.username.data.strip().lower()

        user = db.session.execute(
            db.select(User).where(
                db.func.lower(User.username) == username
            )
        ).scalar_one_or_none()

        if user and user.check_password(form.password.data):

            login_user(user, remember=False)

            flash("Login successful.", "success")

            return redirect(url_for("main.home"))

        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth.route("/logout", methods=["POST"])
def logout():

    if current_user.is_authenticated:
        logout_user()
        flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
