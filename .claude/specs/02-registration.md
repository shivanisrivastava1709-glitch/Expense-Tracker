# Spec: Registration

## Overview
Make the existing registration page functional. `GET /register` already renders a form, but submitting it returns a 405 because the route does not accept POST. This step adds form handling: validate the input, hash the password, store the new user in the `users` table, and send the user to the sign-in page with a success message. It is the first feature to write user data through the database layer from Step 1, and it creates the real accounts that login and logout (Step 3) will authenticate.

## Depends on
- Step 1: Database setup (`users` table, `get_db()`, `init_db()`)

## Routes
- `GET /register` — render the empty registration form (already exists, behaviour unchanged) — public
- `POST /register` — validate the form, create the user, redirect to `/login` — public

Both methods are handled by the existing `register()` view function.

### `POST /register` behaviour

| Case | Response |
| --- | --- |
| Valid input | Create user, flash "Account created. Please sign in.", 302 redirect to `url_for('login')` |
| Any field missing or blank after trimming | 400, re-render form with "All fields are required." |
| Email not in a basic `name@domain.tld` shape | 400, re-render form with "Please enter a valid email address." |
| Password shorter than 8 characters | 400, re-render form with "Password must be at least 8 characters." |
| Email already registered | 409, re-render form with "An account with this email already exists." |

- Checks run in the order listed and only the first error is shown.
- Name and email are trimmed, and email is lowercased before it is validated and stored.
- The password is never trimmed or altered. A password made only of whitespace counts as blank.
- When the form is re-rendered, name and email keep their submitted values. The password is always empty.
- Registering does not log the user in. Sessions belong to Step 3.

## Database changes
No schema changes. The `users` table in `database/db.py` already has `name`, `email` (UNIQUE), `password_hash` and `created_at`.

One new helper in `database/db.py`:

- `create_user(name, email, password)` — hashes the password, inserts the row with a parameterised query, commits, and returns the new user's id. On a duplicate email it lets `sqlite3.IntegrityError` propagate to the caller. The connection is always closed, including on error.

## Templates
- **Create:** none
- **Modify:**
  - `templates/register.html`
    - Change the form action from the hardcoded `/register` to `url_for('register')`
    - Repopulate the name and email inputs after an error
    - Add `minlength="8"` to the password input
  - `templates/login.html`
    - Display flashed messages above the form, using a new `.auth-success` class

## Files to change
- `app.py` — accept POST on `/register`, add the handling above, set `app.secret_key` (required by `flash()`)
- `database/db.py` — add `create_user()`
- `templates/register.html` — see Templates
- `templates/login.html` — see Templates
- `static/css/style.css` — add `.auth-success` beside the existing `.auth-error` rule, which is where the shared auth styles live
- `CLAUDE.md` — update the route table to list `POST /register` as implemented, and remove the outdated warning that `database/db.py` is empty

## Files to create
- `tests/test_registration.py` — tests for the cases in this spec

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (`generate_password_hash`)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No SQL in `app.py`. The route calls `create_user()` and catches `sqlite3.IntegrityError`
- Rely on the UNIQUE constraint to detect duplicate emails. Do not use a separate SELECT check, which would leave a race condition
- Never log, flash or re-render the submitted password
- Read the secret key from the `SECRET_KEY` environment variable, with a clearly labelled development-only fallback
- Validate on the server even though the HTML inputs have `required` and `minlength`
- Use `url_for()` for every internal link and redirect
- Tests must use a temporary database by patching `database.db.DB_PATH`, and must never write to `expense_tracker.db`
- Do not implement login, logout or sessions. `POST /login` still returns 405 after this step

## Definition of done
- [ ] `GET /register` shows the empty form
- [ ] Submitting valid details redirects to `/login`, which shows "Account created. Please sign in."
- [ ] Refreshing `/login` afterwards no longer shows the message
- [ ] The new row in `users` has the correct name, a lowercased email, and a hash rather than the plain password
- [ ] Submitting a blank field, or one containing only spaces, shows "All fields are required." and creates no user
- [ ] An invalid email sent directly to the server (bypassing browser checks) shows the email error and creates no user
- [ ] A 7-character password sent directly to the server shows the password error, and an 8-character password is accepted
- [ ] Registering `demo@spendly.com` shows the duplicate email error, and so does `DEMO@spendly.com`
- [ ] After any error, name and email are still filled in and the password field is empty
- [ ] A name containing HTML, such as `<b>Test</b>`, is shown as text when the form is re-rendered
- [ ] `pytest` passes and leaves `expense_tracker.db` unchanged
- [ ] The app starts on port 5001 without errors
