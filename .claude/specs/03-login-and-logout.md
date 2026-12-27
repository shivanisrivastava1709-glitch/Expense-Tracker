# Spec: Login and Logout

## Overview
Let registered users sign in and out. `GET /login` already renders a form, but submitting it returns a 405, and `/logout` is a stub that returns a raw string. This step checks submitted credentials against the `users` table, records the signed-in user in Flask's session, clears that session on logout, and makes the navbar reflect the current state. It builds on the accounts created by registration (Step 2) and provides the session that the profile page (Step 4) and the expense features (Steps 7 to 9) need to know whose data to show.

## Depends on
- Step 1: Database setup (`users` table, `get_db()`)
- Step 2: Registration (`create_user()`, `app.secret_key`, flashed messages on the login page)

## Routes
- `GET /login` — render the sign-in form (already exists) — public
- `POST /login` — check credentials, start the session, redirect to the landing page — public
- `GET /logout` — clear the session, redirect to `/login` (replaces the stub) — public, harmless when signed out

### `POST /login` behaviour

| Case | Response |
| --- | --- |
| Correct email and password | Start session, 302 redirect to `url_for('landing')` |
| Email or password missing or blank | 400, re-render form with "Email and password are required." |
| Unknown email | 401, re-render form with "Invalid email or password." |
| Wrong password | 401, re-render form with "Invalid email or password." |

- The email is trimmed and lowercased before lookup, matching how registration stores it.
- The password is never trimmed or altered. A password made only of whitespace counts as blank.
- Do not apply the 8-character minimum or the email format check here. The seeded demo password, `demo123`, has only 7 characters and must work.
- When the form is re-rendered, the email keeps its submitted value. The password is always empty.
- The redirect goes to the landing page because `/profile` is still a stub. Step 4 can change the destination.

### `GET /logout` behaviour
- Clear the session, flash "You have been signed out.", and redirect to `url_for('login')`.
- A visitor who is not signed in gets the same redirect, with no message and no error.

### Visiting auth pages while signed in
`/login` and `/register` redirect to `url_for('landing')` for both GET and POST when the session has a `user_id`.

### Session contents
- `user_id` — the user's id
- `user_name` — the user's name, for the navbar

Nothing else about the user goes in the session. Flask's session cookie is signed but not encrypted, so its contents are readable by the client.

## Database changes
No database changes. The `users` table in `database/db.py` already has `email` (UNIQUE) and `password_hash`.

One new helper in `database/db.py`:

- `authenticate_user(email, password)` — looks up the user by email with a parameterised query and verifies the password with `check_password_hash`. Returns the user row on success, or `None` for an unknown email or wrong password. The connection is always closed.

## Templates
- **Create:** none
- **Modify:**
  - `templates/login.html`
    - Change the form action from the hardcoded `/login` to `url_for('login')`
    - Repopulate the email input after an error
  - `templates/base.html`
    - Signed out: show "Sign in" and "Get started", as now
    - Signed in: show the user's name as plain text and a "Sign out" link to `url_for('logout')`

## Files to change
- `app.py` — accept POST on `/login`, implement `/logout`, redirect signed-in users away from `/login` and `/register`, and move `/logout` out of the placeholder section
- `database/db.py` — add `authenticate_user()`
- `templates/login.html` — see Templates
- `templates/base.html` — see Templates
- `static/css/style.css` — add a `.nav-user` rule beside the existing navbar styles, truncating very long names
- `tests/test_registration.py` — remove `test_login_post_is_still_unimplemented`, which asserts the 405 this step replaces
- `CLAUDE.md` — list `POST /login` and `GET /logout` as implemented in the route table, and add `authenticate_user()` to the `db.py` helpers in the architecture section

## Files to create
- `tests/test_login_logout.py` — tests for the cases in this spec

## New dependencies
No new dependencies. Use Flask's built-in `session`, not Flask-Login.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug, and verified with `check_password_hash`. Never compare passwords or hashes directly
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No SQL in `app.py`. The route calls `authenticate_user()`
- Use the same message and status for an unknown email and a wrong password, so the form does not reveal which one was wrong
- Call `session.clear()` before storing the new user at login, and again at logout. At logout, flash after clearing, because flashed messages are stored in the session
- Never log, flash or re-render the submitted password
- Validate on the server even though the HTML inputs have `required`
- Use `url_for()` for every internal link and redirect that this step adds or changes
- Tests must use a temporary database and must never write to `expense_tracker.db`
- Do not implement `/profile` or the expense routes, and do not add access control to them. Those belong to later steps
- Out of scope: "remember me", password reset, rate limiting, and `next` redirects

## Definition of done
- [ ] Signing in as `demo@spendly.com` with `demo123` redirects to the landing page
- [ ] Signing in with ` DEMO@Spendly.com ` and `demo123` sent directly to the server also works
- [ ] A newly registered user can sign in with the password they chose
- [ ] While signed in, the navbar on every page shows the user's name and "Sign out", and hides "Sign in" and "Get started"
- [ ] A wrong password and an unknown email both return 401 with "Invalid email or password."
- [ ] A blank email or password sent directly to the server returns 400 with "Email and password are required."
- [ ] A failed sign-in does not start a session, and the navbar still shows "Sign in"
- [ ] After any error, the email is still filled in and the password field is empty
- [ ] Clicking "Sign out" leads to `/login`, which shows "You have been signed out." once, and the navbar shows "Sign in" again
- [ ] Visiting `/logout` while signed out redirects to `/login` with no message and no error
- [ ] Visiting `/login` or `/register` while signed in redirects to the landing page
- [ ] A user whose name contains HTML, such as `<b>Test</b>`, sees it as text in the navbar
- [ ] `/profile` and the expense routes still return their placeholder text
- [ ] `pytest` passes and leaves `expense_tracker.db` unchanged
- [ ] The app starts on port 5001 without errors
