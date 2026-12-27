import os
import re
import sqlite3

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database.db import (
    authenticate_user,
    create_user,
    get_db,
    init_db,
    seed_db,
)

EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
MIN_PASSWORD_LENGTH = 8

app = Flask(__name__)
# Development-only fallback: set SECRET_KEY in the environment for real use.
app.secret_key = os.environ.get("SECRET_KEY") or "dev-only-secret-key"

with app.app_context():
    init_db()
    seed_db()


def _registration_error(name, email, password):
    """Return the first validation error for a registration, or None."""
    if not name or not email or not password.strip():
        return "All fields are required."
    if not EMAIL_PATTERN.fullmatch(email):
        return "Please enter a valid email address."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    return None


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("landing"))

    if request.method == "GET":
        return render_template("register.html")

    submitted_name = request.form.get("name", "")
    submitted_email = request.form.get("email", "")
    password = request.form.get("password", "")
    name = submitted_name.strip()
    email = submitted_email.strip().lower()

    status = 400
    error = _registration_error(name, email, password)
    if error is None:
        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            status = 409
            error = "An account with this email already exists."

    if error:
        return render_template(
            "register.html",
            error=error,
            name=submitted_name,
            email=submitted_email,
        ), status

    flash("Account created. Please sign in.")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("landing"))

    if request.method == "GET":
        return render_template("login.html")

    submitted_email = request.form.get("email", "")
    password = request.form.get("password", "")
    email = submitted_email.strip().lower()

    if not email or not password.strip():
        return render_template(
            "login.html",
            error="Email and password are required.",
            email=submitted_email,
        ), 400

    user = authenticate_user(email, password)
    if user is None:
        return render_template(
            "login.html",
            error="Invalid email or password.",
            email=submitted_email,
        ), 401

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("landing"))


@app.route("/logout")
def logout():
    was_signed_in = "user_id" in session
    session.clear()
    # Flash after clearing: flashed messages are stored in the session.
    if was_signed_in:
        flash("You have been signed out.")
    return redirect(url_for("login"))


@app.route("/terms", methods=["GET"])
def terms():
    return render_template("terms.html")


@app.route("/privacy", methods=["GET"])
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/profile")
def profile():
    return "Profile page — coming in Step 4"


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
