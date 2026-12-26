import sqlite3

import pytest
from werkzeug.security import check_password_hash

from database.db import create_user, get_db

SUCCESS = b"Account created. Please sign in."
REQUIRED = b"All fields are required."
BAD_EMAIL = b"Please enter a valid email address."
SHORT_PASSWORD = b"Password must be at least 8 characters."
DUPLICATE = b"An account with this email already exists."


def form(**overrides):
    data = {
        "name": "Asha Rao",
        "email": "asha@example.com",
        "password": "s3cret-pass",
    }
    data.update(overrides)
    return data


def get_users():
    conn = get_db()
    try:
        return conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    finally:
        conn.close()


def assert_rejected(response, status, message):
    assert response.status_code == status
    assert message in response.data
    assert len(get_users()) == 1  # only the seeded demo user


def test_get_shows_empty_form(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert response.data.count(b'value=""') == 2
    assert b"auth-error" not in response.data


def test_success_redirects_and_shows_message_once(client):
    response = client.post("/register", data=form())
    assert response.status_code == 302
    assert response.location == "/login"
    assert SUCCESS in client.get("/login").data
    assert SUCCESS not in client.get("/login").data


def test_stored_user_is_normalised_and_hashed(client):
    client.post(
        "/register", data=form(name="  Asha Rao ", email=" Asha@Example.COM ")
    )
    user = get_users()[-1]
    assert user["name"] == "Asha Rao"
    assert user["email"] == "asha@example.com"
    assert user["password_hash"] != "s3cret-pass"
    assert check_password_hash(user["password_hash"], "s3cret-pass")


@pytest.mark.parametrize("field", ["name", "email", "password"])
@pytest.mark.parametrize("value", [None, "", " " * 10])
def test_blank_fields_rejected(client, field, value):
    data = form()
    if value is None:
        del data[field]
    else:
        data[field] = value
    assert_rejected(client.post("/register", data=data), 400, REQUIRED)


@pytest.mark.parametrize(
    "email", ["plain", "a@b", "a b@example.com", "a@@example.com", "@example.com"]
)
def test_malformed_email_rejected(client, email):
    response = client.post("/register", data=form(email=email))
    assert_rejected(response, 400, BAD_EMAIL)


def test_seven_character_password_rejected(client):
    response = client.post("/register", data=form(password="1234567"))
    assert_rejected(response, 400, SHORT_PASSWORD)


def test_eight_character_password_accepted(client):
    response = client.post("/register", data=form(password="12345678"))
    assert response.status_code == 302


def test_password_spaces_are_preserved(client):
    client.post("/register", data=form(password=" secret pass "))
    password_hash = get_users()[-1]["password_hash"]
    assert check_password_hash(password_hash, " secret pass ")
    assert not check_password_hash(password_hash, "secret pass")


def test_only_first_error_is_shown(client):
    response = client.post(
        "/register", data=form(name="", email="bad", password="short")
    )
    assert_rejected(response, 400, REQUIRED)
    assert BAD_EMAIL not in response.data
    assert SHORT_PASSWORD not in response.data

    response = client.post("/register", data=form(email="bad", password="short"))
    assert_rejected(response, 400, BAD_EMAIL)
    assert SHORT_PASSWORD not in response.data


@pytest.mark.parametrize("email", ["demo@spendly.com", "DEMO@spendly.com"])
def test_duplicate_email_rejected(client, email):
    response = client.post("/register", data=form(email=email))
    assert_rejected(response, 409, DUPLICATE)


@pytest.mark.parametrize(
    "overrides", [{"email": "Bad-Email"}, {"email": "DEMO@spendly.com"}]
)
def test_error_keeps_name_and_email_but_not_password(client, overrides):
    response = client.post("/register", data=form(**overrides))
    assert b'value="Asha Rao"' in response.data
    assert f'value="{overrides["email"]}"'.encode() in response.data
    assert b"s3cret-pass" not in response.data


def test_submitted_html_is_escaped(client):
    response = client.post(
        "/register", data=form(name='"><b>Test</b>', email="bad")
    )
    assert b"<b>Test</b>" not in response.data
    assert b"&lt;b&gt;Test&lt;/b&gt;" in response.data


def test_create_user_returns_id_and_raises_on_duplicate(app):
    user_id = create_user("Asha", "asha@example.com", "s3cret-pass")
    assert get_users()[-1]["id"] == user_id
    with pytest.raises(sqlite3.IntegrityError):
        create_user("Other", "asha@example.com", "s3cret-pass")


def test_login_post_is_still_unimplemented(client):
    assert client.post("/login").status_code == 405
