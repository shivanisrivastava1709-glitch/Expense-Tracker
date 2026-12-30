# Spec: Profile Page Design

## Overview
Replace the `/profile` stub with a designed, read-only profile page. It shows the signed-in user's account details, a summary of their spending, a breakdown by category, and their most recent expenses. Registration and login (Steps 2 and 3) gave users accounts and sessions, but signing in does not yet lead to anything personal. This is the first page that requires a signed-in user and the first to read from the `expenses` table, so it sets the access-control and layout patterns that the expense features (Steps 7 to 9) will reuse.

## Depends on
- Step 1: Database setup (`users` and `expenses` tables, `get_db()`, seeded demo expenses)
- Step 2: Registration (accounts, including new ones with no expenses)
- Step 3: Login and logout (`session["user_id"]`, signed-in navbar)

## Routes
- `GET /profile` — render the signed-in user's profile page (replaces the stub) — logged-in

### `GET /profile` behaviour

| Case | Response |
| --- | --- |
| Signed in | 200, render `profile.html` with that user's data |
| Not signed in | Flash "Please sign in to view your profile.", 302 redirect to `url_for('login')` |
| Session refers to a user that no longer exists | Clear the session, then respond as for not signed in |

The user id comes only from the session, never from the URL, query string or form.

A successful `POST /login` now redirects to `url_for('profile')` instead of the landing page.

## Page design

One centred column, in this order:

1. **Account header** — an avatar circle with the first letter of the name in uppercase, the name as the page's `<h1>`, the email, and "Member since December 2026" (month and year from `created_at`)
2. **Summary cards** — total spent, number of expenses, and top category
3. **Spending by category** — one row per category that has expenses, highest total first, showing the name, a bar, and the amount. Each bar represents the category's share of the total
4. **Recent expenses** — a table of the 5 latest expenses with date, description, category and amount

Details:
- All figures cover all time, and the headings say so where it could be unclear.
- Amounts use the rupee sign, thousands separators and two decimals, such as `₹1,234.50`, matching the currency on the landing page.
- Dates display as `25 Dec 2026`.
- A missing description displays as `—`.
- If two categories tie, order them alphabetically. The first one is the top category.
- With no expenses, the cards show `₹0.00`, `0` and `—`, and sections 3 and 4 show sample data. A "No expenses yet." note and a "Sample" tag on both headings make this clear. Sample data is display-only and never saved to the database.
- On screens up to 600px wide the cards stack, and long names, emails and descriptions wrap or truncate without making the page scroll sideways.
- Reuse the existing look: `--font-display` for headings, `--paper-card` cards with `--border` and `--radius-md`.

## Database changes
No database changes. The `users` and `expenses` tables in `database/db.py` already have every column needed.

New read-only helpers in `database/db.py`, each closing its connection on every path:

- `get_user_by_id(user_id)` — returns `id`, `name`, `email` and `created_at`, or `None`. It does not select `password_hash`
- `get_category_totals(user_id)` — returns `category`, `total` and `expense_count` per category, ordered by total descending, then category name
- `get_recent_expenses(user_id, limit=5)` — returns the latest expenses, ordered by `date` descending, then `id` descending

The route derives the overall total, expense count and top category from `get_category_totals()`, so no separate summary query is needed.

## Templates
- **Create:**
  - `templates/profile.html` — the page described above, loading `profile.css` through the `head` block
- **Modify:**
  - `templates/base.html` — turn the signed-in user's name in the navbar into a link to `url_for('profile')`, keeping the `.nav-user` class

## Files to change
- `app.py` — implement `/profile`, move it out of the placeholder section, and add small display-formatting helpers or template filters for amounts and dates
- `database/db.py` — add the three helpers
- `templates/base.html` — see Templates
- `static/css/style.css` — keep the `.nav-user` link visible at 600px and below. The existing mobile rule hides every navbar link except `.nav-cta` and `.nav-signout`
- `tests/test_login_logout.py` — remove the `/profile` case from the placeholder-route test, and update any navbar assertion affected by the name becoming a link
- `CLAUDE.md` — mark `GET /profile` as implemented, and add the new helpers and `profile.css` to the architecture section

## Files to create
- `templates/profile.html` — the profile page
- `static/css/profile.css` — styles used only by this page
- `tests/test_profile.py` — tests for the cases in this spec

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug (this step does not handle passwords, and must never pass a hash to a template)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No SQL in `app.py`
- Every expense query filters by `user_id`
- No inline `style` attributes or `<style>` tags. Use a `<progress>` element for the category bars, so their values do not need inline widths
- Do not convey information by colour alone. Every bar has its category name and amount as text
- Rely on Jinja2 autoescaping. Never use `|safe` on user data
- Use `url_for()` for every internal link and redirect
- When clearing a stale session, flash after clearing, because flashed messages are stored in the session
- Tests must use a temporary database and must never write to `expense_tracker.db`
- Do not implement the expense routes, and do not link to them while they are stubs
- Out of scope: editing the profile, changing the password, avatar uploads, and date filters

## Definition of done
- [ ] Visiting `/profile` while signed out redirects to `/login`, which shows "Please sign in to view your profile." once
- [ ] Signing in as `demo@spendly.com` opens `/profile`, and so does clicking the name in the navbar
- [ ] The header shows the user's initial, name, email, and the month and year they joined
- [ ] For a freshly seeded database, the demo user's cards show `₹180.84`, `8` and `Bills`
- [ ] The breakdown lists the demo user's 7 categories from highest to lowest, with Food combined as `₹20.90`
- [ ] Recent expenses shows exactly 5 rows, newest first, starting with "Lunch"
- [ ] A newly registered user sees `₹0.00`, `0`, `—`, "No expenses yet." and labelled sample data, which disappears after their first real expense
- [ ] Two users with different expenses each see only their own
- [ ] `/profile?user_id=1` still shows the signed-in user's own data
- [ ] If the signed-in user's row is deleted, visiting `/profile` signs them out and redirects to `/login`
- [ ] An expense with no description shows `—`
- [ ] A name or description containing HTML, such as `<b>Test</b>`, appears as text
- [ ] The page source does not contain the password hash
- [ ] At 375px wide the cards stack, the page does not scroll sideways, and the navbar name link is still visible
- [ ] The expense routes still return their placeholder text
- [ ] `pytest` passes and leaves `expense_tracker.db` unchanged
- [ ] The app starts on port 5001 without errors
