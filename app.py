import os
import re
import sqlite3
from datetime import date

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
    get_category_totals,
    get_db,
    get_recent_expenses,
    get_user_by_id,
    init_db,
    seed_db,
)

EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
MIN_PASSWORD_LENGTH = 8

# Shown on the profile page, labelled as sample data, until the user has
# expenses of their own. Never saved to the database.
SAMPLE_EXPENSES = (
    {"date": "2026-12-28", "description": "Groceries",
     "category": "Food", "amount": 640},
    {"date": "2026-12-26", "description": "Electricity bill",
     "category": "Bills", "amount": 1800},
    {"date": "2026-12-23", "description": "Metro card",
     "category": "Transport", "amount": 220},
    {"date": "2026-12-20", "description": "Movie night",
     "category": "Entertainment", "amount": 450},
    {"date": "2026-12-18", "description": "Winter jacket",
     "category": "Shopping", "amount": 1250},
)
# One sample expense per category, so each amount is also its category total.
SAMPLE_CATEGORIES = tuple(
    {"category": expense["category"], "total": expense["amount"]}
    for expense in sorted(
        SAMPLE_EXPENSES, key=lambda expense: expense["amount"], reverse=True
    )
)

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


@app.template_filter("rupees")
def rupees(amount):
    """Format an amount as rupees, e.g. ₹1,234.50."""
    return f"₹{amount:,.2f}"


@app.template_filter("display_date")
def display_date(value, month_only=False):
    """Format a stored date or timestamp, e.g. 25 Dec 2026 or December 2026.

    Values that are not valid dates are returned unchanged.
    """
    try:
        parsed = date.fromisoformat(value[:10])
    except ValueError:
        return value
    if month_only:
        return f"{parsed:%B %Y}"
    # strftime has no portable code for a day without a leading zero.
    return f"{parsed.day} {parsed:%b %Y}"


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
    return redirect(url_for("profile"))


@app.route("/logout")
def logout():
    was_signed_in = "user_id" in session
    session.clear()
    # Flash after clearing: flashed messages are stored in the session.
    if was_signed_in:
        flash("You have been signed out.")
    return redirect(url_for("login"))


@app.route("/profile")
def profile():
    user = get_user_by_id(session["user_id"]) if "user_id" in session else None
    if user is None:
        # Drops a stale session, and stops repeat visits stacking messages.
        session.clear()
        flash("Please sign in to view your profile.")
        return redirect(url_for("login"))

    categories = get_category_totals(user["id"])
    # One check decides both sections, so sample rows are always labelled.
    is_sample = not categories
    if is_sample:
        recent_expenses = SAMPLE_EXPENSES
    else:
        recent_expenses = get_recent_expenses(user["id"])

    return render_template(
        "profile.html",
        user=user,
        categories=SAMPLE_CATEGORIES if is_sample else categories,
        is_sample=is_sample,
        total_spent=sum(row["total"] for row in categories),
        expense_count=sum(row["expense_count"] for row in categories),
        top_category=categories[0]["category"] if categories else None,
        recent_expenses=recent_expenses,
    )


@app.route("/terms", methods=["GET"])
def terms():
    return render_template("terms.html")


@app.route("/privacy", methods=["GET"])
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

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
