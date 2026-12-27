import re

import pytest

from database.db import authenticate_user, create_user, get_db

REQUIRED = b"Email and password are required."
INVALID = b"Invalid email or password."
SIGNED_OUT = b"You have been signed out."
REGISTERED = b"Account created. Please sign in."

DEMO = {"email": "demo@spendly.com", "password": "demo123"}


def sign_in(client, **overrides):
    return client.post("/login", data={**DEMO, **overrides})


def session_data(client):
    with client.session_transaction() as current:
        return dict(current)


def navbar(client, path="/"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'<nav class="navbar">.*?</nav>', html, re.DOTALL).group()


def count_users():
    conn = get_db()
    try:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()


def assert_rejected(client, response, status, message):
    assert response.status_code == status
    assert message in response.data
    assert "user_id" not in session_data(client)
    assert "Sign in" in navbar(client)


def test_get_shows_empty_form(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b'value=""' in response.data
    assert b"auth-error" not in response.data


@pytest.mark.parametrize("email", ["demo@spendly.com", " DEMO@Spendly.com "])
def test_demo_user_can_sign_in(client, email):
    response = sign_in(client, email=email)
    assert response.status_code == 302
    assert response.location == "/"
    data = session_data(client)
    assert set(data) == {"user_id", "user_name"}
    assert data["user_name"] == "Demo User"


def test_registered_user_can_sign_in_with_exact_password(client):
    credentials = {"email": "asha@example.com", "password": " secret pass "}
    client.post("/register", data={"name": "Asha Rao", **credentials})

    trimmed = sign_in(client, email="asha@example.com", password="secret pass")
    assert_rejected(client, trimmed, 401, INVALID)

    assert client.post("/login", data=credentials).status_code == 302
    assert session_data(client)["user_name"] == "Asha Rao"


@pytest.mark.parametrize("field", ["email", "password"])
@pytest.mark.parametrize("value", [None, "", "   "])
def test_blank_fields_rejected(client, field, value):
    data = dict(DEMO)
    if value is None:
        del data[field]
    else:
        data[field] = value
    assert_rejected(client, client.post("/login", data=data), 400, REQUIRED)


@pytest.mark.parametrize(
    "overrides",
    [
        {"password": "wrong-pass"},
        {"email": "nobody@example.com"},
        {"email": "' OR '1'='1"},
    ],
)
def test_bad_credentials_rejected(client, overrides):
    assert_rejected(client, sign_in(client, **overrides), 401, INVALID)


@pytest.mark.parametrize(
    "password, status", [("wrong-pass", 401), ("   ", 400)]
)
def test_error_keeps_email_but_not_password(client, password, status):
    response = sign_in(client, email="DEMO@spendly.com", password=password)
    assert response.status_code == status
    assert b'value="DEMO@spendly.com"' in response.data
    assert f'value="{password}"'.encode() not in response.data
    assert b"wrong-pass" not in response.data


def test_submitted_email_is_escaped(client):
    response = sign_in(client, email='"><b>Test</b>')
    assert b"<b>Test</b>" not in response.data
    assert b"&lt;b&gt;Test&lt;/b&gt;" in response.data


@pytest.mark.parametrize("path", ["/", "/terms", "/privacy"])
def test_navbar_reflects_session(client, path):
    signed_out = navbar(client, path)
    assert "Sign in" in signed_out
    assert "Get started" in signed_out
    assert "Sign out" not in signed_out

    sign_in(client)
    signed_in = navbar(client, path)
    assert "Demo User" in signed_in
    assert 'href="/logout"' in signed_in
    assert "Sign in" not in signed_in
    assert "Get started" not in signed_in


def test_name_is_escaped_in_navbar(client):
    create_user("<b>Test</b>", "html@example.com", "s3cret-pass")
    sign_in(client, email="html@example.com", password="s3cret-pass")
    nav = navbar(client)
    assert "<b>Test</b>" not in nav
    assert "&lt;b&gt;Test&lt;/b&gt;" in nav


def test_logout_clears_session_and_shows_message_once(client):
    sign_in(client)
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.location == "/login"
    data = session_data(client)
    assert "user_id" not in data
    assert "user_name" not in data

    page = client.get("/login").data
    assert SIGNED_OUT in page
    assert SIGNED_OUT not in client.get("/login").data
    assert "Sign in" in navbar(client)


def test_logout_when_signed_out_shows_no_message(client):
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.location == "/login"
    assert b"auth-success" not in client.get("/login").data


def test_logout_when_signed_out_drops_pending_message(client):
    client.post(
        "/register",
        data={
            "name": "Asha",
            "email": "asha@example.com",
            "password": "s3cret-pass",
        },
    )
    client.get("/logout")
    assert REGISTERED not in client.get("/login").data


@pytest.mark.parametrize("path", ["/login", "/register"])
@pytest.mark.parametrize("method", ["GET", "POST"])
def test_auth_pages_redirect_when_signed_in(client, path, method):
    sign_in(client)
    before = session_data(client)
    response = client.open(
        path,
        method=method,
        data={
            "name": "Asha",
            "email": "asha@example.com",
            "password": "s3cret-pass",
        },
    )
    assert response.status_code == 302
    assert response.location == "/"
    assert count_users() == 1
    assert session_data(client) == before


@pytest.mark.parametrize(
    "path, text",
    [
        ("/profile", "Profile page — coming in Step 4"),
        ("/expenses/add", "Add expense — coming in Step 7"),
        ("/expenses/1/edit", "Edit expense — coming in Step 8"),
        ("/expenses/1/delete", "Delete expense — coming in Step 9"),
    ],
)
def test_later_steps_are_still_placeholders(client, path, text):
    assert client.get(path).get_data(as_text=True) == text


def test_authenticate_user(app):
    user = authenticate_user("demo@spendly.com", "demo123")
    assert user["name"] == "Demo User"
    assert authenticate_user("demo@spendly.com", "wrong-pass") is None
    assert authenticate_user("nobody@example.com", "demo123") is None
