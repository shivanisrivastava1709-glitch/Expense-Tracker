import re

import pytest

from app import display_date, rupees
from database.db import (
    create_user,
    get_category_totals,
    get_db,
    get_recent_expenses,
    get_user_by_id,
)

SIGN_IN_FIRST = "Please sign in to view your profile."
EMPTY = "No expenses yet."
PASSWORD = "s3cret-pass"


def execute(sql, params=()):
    conn = get_db()
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def add_expense(user_id, amount, category="Food", day="2026-01-05",
                description="Item"):
    execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, day, description),
    )


def sign_in(client, email="demo@spendly.com", password="demo123"):
    response = client.post(
        "/login", data={"email": email, "password": password}
    )
    assert response.status_code == 302


@pytest.fixture
def asha(client):
    """A signed-in user with no expenses. Returns their id."""
    user_id = create_user("Asha", "asha@example.com", PASSWORD)
    sign_in(client, "asha@example.com", PASSWORD)
    return user_id


def profile_html(client, path="/profile"):
    response = client.get(path)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def texts(html, tag, css_class):
    pattern = rf'<{tag} class="{css_class}"[^>]*>(.*?)</{tag}>'
    return re.findall(pattern, html, re.DOTALL)


def stats(html):
    return texts(html, "p", "profile-stat-value")


def descriptions(html):
    return texts(html, "td", "profile-description")


# Access

def test_signed_out_redirects_with_message_once(client):
    for _ in range(2):
        response = client.get("/profile")
        assert response.status_code == 302
        assert response.location == "/login"
    page = client.get("/login").get_data(as_text=True)
    assert page.count(SIGN_IN_FIRST) == 1
    assert SIGN_IN_FIRST not in client.get("/login").get_data(as_text=True)


def test_deleted_user_is_signed_out(client, asha):
    execute("DELETE FROM users WHERE id = ?", (asha,))
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.location == "/login"
    with client.session_transaction() as current:
        assert "user_id" not in current
        assert "user_name" not in current
    assert SIGN_IN_FIRST in client.get("/login").get_data(as_text=True)


def test_users_see_only_their_own_data(client, asha):
    add_expense(asha, 99, "Health", description="Asha only")
    for path in ("/profile", "/profile?user_id=1"):
        html = profile_html(client, path)
        assert "asha@example.com" in html
        assert stats(html) == ["₹99.00", "1", "Health"]
        assert descriptions(html) == ["Asha only"]

    client.get("/logout")
    sign_in(client)
    assert "Asha only" not in profile_html(client)


# Demo data

def test_demo_user_summary_and_lists(client):
    sign_in(client)
    html = profile_html(client)
    assert stats(html) == ["₹180.84", "8", "Bills"]
    assert texts(html, "span", "profile-category-name") == [
        "Bills", "Shopping", "Health", "Food",
        "Entertainment", "Other", "Transport",
    ]
    assert texts(html, "span", "profile-amount") == [
        "₹60.00", "₹45.20", "₹25.00", "₹20.90", "₹15.99", "₹10.00", "₹3.75",
    ]
    assert descriptions(html) == [
        "Lunch", "Gift wrap", "New shoes", "Movie night", "Pharmacy",
    ]
    assert EMPTY not in html


def test_expense_row_and_bar_values(client, asha):
    add_expense(asha, 1500, "Bills", "2026-01-05", "Rent")
    add_expense(asha, 500, "Food", "2026-01-04", "Dinner")
    html = profile_html(client)
    assert texts(html, "td", "profile-date") == ["5 Jan 2026", "4 Jan 2026"]
    assert texts(html, "td", "profile-expense-category") == ["Bills", "Food"]
    assert texts(html, "td", "profile-amount") == ["₹1,500.00", "₹500.00"]
    bars = re.findall(r'<progress[^>]*value="([^"]+)" max="([^"]+)"', html)
    assert [(float(value), float(top)) for value, top in bars] == [
        (1500, 2000), (500, 2000),
    ]


# Header

def test_header_shows_account_details(client):
    user_id = create_user("asha rao", "rao@example.com", PASSWORD)
    execute(
        "UPDATE users SET created_at = ? WHERE id = ?",
        ("2025-03-09 10:00:00", user_id),
    )
    sign_in(client, "rao@example.com", PASSWORD)
    html = profile_html(client)
    assert texts(html, "div", "profile-avatar") == ["A"]
    assert texts(html, "h1", "profile-name") == ["asha rao"]
    assert texts(html, "p", "profile-email") == ["rao@example.com"]
    assert texts(html, "p", "profile-joined") == ["Member since March 2025"]


def test_missing_join_date_is_hidden(client, asha):
    execute("UPDATE users SET created_at = NULL WHERE id = ?", (asha,))
    assert "Member since" not in profile_html(client)


def test_navbar_name_links_to_profile(client):
    sign_in(client)
    html = client.get("/").get_data(as_text=True)
    assert '<a href="/profile" class="nav-user">Demo User</a>' in html


# Edge cases

def test_new_user_sees_labelled_sample_data(client, asha):
    html = profile_html(client)
    assert stats(html) == ["₹0.00", "0", "—"]
    assert html.count(EMPTY) == 1
    assert len(texts(html, "span", "profile-sample-tag")) == 2
    assert texts(html, "span", "profile-category-name") == [
        "Bills", "Shopping", "Food", "Entertainment", "Transport",
    ]
    assert html.count('max="4360"') == 5
    assert descriptions(html) == [
        "Groceries", "Electricity bill", "Metro card", "Movie night",
        "Winter jacket",
    ]
    assert get_recent_expenses(asha) == []


def test_sample_data_disappears_after_first_expense(client, asha):
    add_expense(asha, 5, description="Real")
    html = profile_html(client)
    assert descriptions(html) == ["Real"]
    assert texts(html, "span", "profile-category-name") == ["Food"]
    assert "profile-sample" not in html


def test_tied_categories_are_alphabetical_despite_float_noise(app):
    user_id = create_user("Asha", "asha@example.com", PASSWORD)
    # 0.1 + 0.2 is slightly more than 0.3 in floating point.
    add_expense(user_id, 0.1, "Transport")
    add_expense(user_id, 0.2, "Transport")
    add_expense(user_id, 0.3, "Food")
    rows = get_category_totals(user_id)
    assert [tuple(row) for row in rows] == [
        ("Food", 0.3, 1), ("Transport", 0.3, 2),
    ]


def test_recent_expenses_order_and_limit(app):
    user_id = create_user("Asha", "asha@example.com", PASSWORD)
    add_expense(user_id, 1, day="2026-01-02", description="first")
    add_expense(user_id, 1, day="2026-01-02", description="second")
    add_expense(user_id, 1, day="2026-01-01", description="oldest")
    rows = get_recent_expenses(user_id)
    assert [row["description"] for row in rows] == [
        "second", "first", "oldest",
    ]
    assert len(get_recent_expenses(user_id, limit=2)) == 2


@pytest.mark.parametrize("description", [None, ""])
def test_missing_description_shows_dash(client, asha, description):
    add_expense(asha, 5, description=description)
    assert descriptions(profile_html(client)) == ["—"]


def test_zero_total_still_lists_expenses(client, asha):
    add_expense(asha, 0, description="Free sample")
    html = profile_html(client)
    assert stats(html) == ["₹0.00", "1", "Food"]
    assert descriptions(html) == ["Free sample"]
    assert 'max="1"' in html
    assert EMPTY not in html


# Safety

def test_user_content_is_escaped(client):
    user_id = create_user("<b>Test</b>", "html@example.com", PASSWORD)
    add_expense(user_id, 5, description="<i>Snack</i>")
    sign_in(client, "html@example.com", PASSWORD)
    html = profile_html(client)
    assert "<b>Test</b>" not in html
    assert "<i>Snack</i>" not in html
    assert texts(html, "h1", "profile-name") == ["&lt;b&gt;Test&lt;/b&gt;"]
    assert descriptions(html) == ["&lt;i&gt;Snack&lt;/i&gt;"]


def test_password_hash_is_never_exposed(client, asha):
    assert get_user_by_id(asha).keys() == ["id", "name", "email", "created_at"]
    conn = get_db()
    try:
        password_hash = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (asha,)
        ).fetchone()[0]
    finally:
        conn.close()
    assert password_hash not in profile_html(client)


def test_get_user_by_id_unknown(app):
    assert get_user_by_id(9999) is None


# Filters

def test_rupees():
    assert rupees(0) == "₹0.00"
    assert rupees(1234.5) == "₹1,234.50"


def test_display_date():
    assert display_date("2026-12-25") == "25 Dec 2026"
    assert display_date("2026-12-05 08:30:00") == "5 Dec 2026"
    assert display_date("2026-12-05 08:30:00", month_only=True) == (
        "December 2026"
    )
    assert display_date("not a date") == "not a date"
