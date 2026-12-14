# Quickstart: Login & Accounts

Validation guide for module 006. It also bootstraps the whole project, since this module sets it up. Endpoint details are in [contracts/api.md](./contracts/api.md); field and session rules are in [data-model.md](./data-model.md).

## Prerequisites

- Python 3.12, Node.js 20 or later with npm, PostgreSQL 16 running locally.
- An empty database, for example: `createdb portal`.
- Development email uses Django's console backend: emails, including invite and reset links, are printed in the terminal that runs the backend.

## 1. Bootstrap the project

Environment for the backend (bash; in PowerShell use `$env:NAME = "value"`):

```bash
export DJANGO_SECRET_KEY=dev-only-secret
export DJANGO_DEBUG=1
export DB_NAME=portal DB_USER=postgres DB_PASSWORD=postgres DB_HOST=localhost DB_PORT=5432
export OFFICE_TIME_ZONE=Asia/Kolkata          # the office time zone
export DEFAULT_FROM_EMAIL=ta-team@example.com
export EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
export PORTAL_BASE_URL=http://localhost:5173
```

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate                     # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python manage.py migrate
python manage.py create_admin                 # prompts for email, name, password
python manage.py runserver 8000
```

Frontend (second terminal):

```bash
cd frontend
npm install
npm run dev                                   # http://localhost:5173, proxies /api to :8000
```

Worker (third terminal, available once module 002 is in place; same environment variables):

```bash
cd backend
python manage.py run_timer_worker
```

Expected: `migrate` completes without errors; `create_admin` refuses a password without a letter and a number, and prints a success line otherwise; `http://localhost:5173` redirects to `/login`.

Automated checks for the high-risk logic:

```bash
cd backend
pytest accounts
```

Expected: all tests pass (lockout, session expiry, deactivation, link expiry and one-time use, reset request response).

Lint and format:

```bash
cd backend && ruff check . && ruff format --check .
cd frontend && npm run lint && npx prettier --check src
```

## 2. User Story 1: Sign in and out

1. Open `http://localhost:5173/live-view` without signing in. Expected: the login page is shown.
2. Sign in as the admin with a wrong password. Expected: "Email or password is incorrect."
3. Sign in with an unknown email. Expected: the same message.
4. Sign in with the right password. Expected: the portal opens; the nav shows TA member management (admin only).
5. Press logout. Expected: the login page is shown; opening `/live-view` shows the login page again.
6. Lockout: with a second account (from scenario 4), enter a wrong password 5 times. Expected: the 5th attempt and then a correct password both show "Too many wrong passwords. Try again after 15 minutes."
   To skip the wait: `python manage.py shell -c "from accounts.models import Account; Account.objects.filter(email='<email>').update(locked_until=None)"`. Expected: the right password now works.

## 3. User Story 2: Automatic logout

Sessions are checked on the next request, so set the session's `last_activity` back instead of waiting.

1. Sign in in the browser and copy the `sessionid` cookie value from the browser's developer tools.
2. Idle (2 hours):

   ```bash
   python manage.py shell -c "from django.contrib.sessions.backends.db import SessionStore as S; s=S('<sessionid>'); s['last_activity']-=2*3600+60; s.save()"
   ```

   Then click anything in the portal. Expected: the login page is shown.
3. Midnight: sign in again, copy the new `sessionid`, and set `last_activity` to one minute before the last office midnight:

   ```bash
   python manage.py shell -c "from datetime import datetime,time; from django.utils import timezone as tz; from django.contrib.sessions.backends.db import SessionStore as S; m=datetime.combine(tz.localdate(),time.min,tzinfo=tz.get_current_timezone()); s=S('<sessionid>'); s['last_activity']=int(m.timestamp())-60; s.save()"
   ```

   Click anything. Expected: the login page is shown. If the current office time is after 02:00 this time is also more than 2 hours ago; the automated test `backend/accounts/tests/test_session_expiry.py` checks the midnight rule on its own with a mocked clock.
4. Background poll: open the live view (module 004) and leave it. With the idle step above applied, the next poll returns 401 and the page moves to the login page within 3 seconds. Without it, a session left on the live view for over 2 hours still ends, because polls do not count as activity.
5. Timers keep running: with an interview started (module 002) and the worker running, log out every user. Expected: the worker still sends reminders and performs automatic checkout.

## 4. User Story 3: Invite and set a password

1. As admin, add a TA member on `/ta-members`. Expected: an invite email with a `/set-password?uid=...&token=...` link is printed in the backend terminal.
2. Open the link and enter `short1`. Expected: refused with the rules shown. Enter `password` (no digit). Expected: refused.
3. Enter a valid password, for example `Welcome123`. Expected: success message; sign-in with the new password works.
4. Open the same link again. Expected: "This link has expired."
5. Add another TA member and keep their invite link. Press "Resend invite" on that row. Open the first link. Expected: expired. The new link works.
6. Expiry after 24 hours is checked by `backend/accounts/tests/test_password_links.py` with a mocked clock.

## 5. User Story 4: Admin manages TA member accounts

1. Add a TA member with an email already used by the admin or an interviewer. Expected: "This email already belongs to an account."
2. Sign in as an active TA member in a second browser profile. As admin, deactivate that member. In the TA member's browser, click anything. Expected: the login page is shown; signing in with the right password is refused.
3. Reactivate the member. Expected: they can sign in with their existing password.
4. As the TA member, open `/ta-members`. Expected: not shown in the nav; opening the URL shows the not-allowed page, and `GET /api/ta-members` returns 403.
5. Check that the portal offers no control to create, promote, deactivate or delete an admin, and no delete control for any account.

## 6. User Story 5: Reset a forgotten password

1. On `/reset-password`, submit an unknown email, then a deactivated member's email, then an active member's email. Expected: the same message each time; a reset email is printed only for the active member.
2. Sign the active member in on two browsers. Open the reset link in a third and set a new password. Expected: both signed-in browsers show the login page on their next action; the old password is refused; the new password works.
3. Open the same reset link again. Expected: "This link has expired."
4. As admin, press "Send reset link" for a TA member. Expected: a reset email is printed. For a deactivated member, the action is refused.
