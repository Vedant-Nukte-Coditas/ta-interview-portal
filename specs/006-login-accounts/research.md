# Research: Login & Accounts

Portal stack: Django + Django Ninja (JSON API), PostgreSQL and one background worker on the backend; React + TypeScript (Vite), Tailwind CSS + shadcn/ui, TanStack Query, React Router and React Hook Form + Zod on the frontend.


## What this module needs

- Three roles (admin, TA member, interviewer); one account per email.
- Email and password sign-in; password rules; lockout for 15 minutes after 5 wrong passwords in a row.
- Invite and reset links that expire after 24 hours or after one use.
- Logout button, logout after 2 hours idle, and everyone logged out at midnight in the office time zone.
- A deactivated user loses access within 5 seconds (SC-004).
- Admins created only during setup.

## Backend choices

| Need | Choice | Reason |
|------|--------|--------|
| Accounts and roles | Django custom user model with email as the login and a `role` field | Django's auth, sessions and password hashing are built in and well tested. A unique constraint on email gives one account per email. |
| API sign-in | Django session cookie, checked by Django Ninja's `django_auth` | Server-side sessions make immediate logout and deactivation simple. Django Ninja checks the CSRF token automatically for cookie auth. |
| CSRF | A `GET /api/csrf` endpoint sets the CSRF cookie; the frontend sends it back in the `X-CSRFToken` header | The documented Django Ninja pattern for single-page apps. |
| Same origin | In production Django serves the built React files, so the API and the app share one domain; in development the Vite dev server proxies `/api` to Django | Session cookies work without any cross-site cookie or CORS setup. |
| Password storage | Django's password hashers (Argon2 if installed, PBKDF2 otherwise) | Passwords are never stored in plain text. |
| Password rules | Django password validators: minimum length 8, plus one small validator for "a letter and a number" | Uses the built-in validator system. |
| Lockout | Failed-attempt count and `locked_until` on the account, checked in a custom authentication backend | About 20 lines of code. No extra package needed. |
| Invite and reset links | Django `PasswordResetTokenGenerator` with `PASSWORD_RESET_TIMEOUT = 86400` | Links expire after 24 hours. The token is tied to the password, last login and email, so it stops working after one use and when the email changes. |
| Reset ends all sessions | Django's session auth hash | Changing the password ends every other session automatically. |
| Reset request does not reveal accounts | The endpoint returns the same response for every email | Matches FR-011. |
| Deactivation takes effect at once | `is_active` checked on every request by Django's session authentication | The next API call returns 401. With the live view polling every 3 seconds, a deactivated user is signed out within the 5-second target. |
| 2-hour idle logout and midnight logout | Middleware that keeps a `last_activity` time in the session and ends the session when it is more than 2 hours old or from before the last office midnight; requests marked as background (live view polling) do not update `last_activity` | Polling every 3 seconds would otherwise keep every open screen signed in forever. No scheduled job needed. |
| Office time zone | `TIME_ZONE` setting with `USE_TZ = True`; times stored in UTC | All times are shown in the office time zone, as required. |
| Admins only at setup | Created with a management command (`create_admin`); no admin-creation endpoint | The portal has no way to create or promote admins. |
| Permissions by role | A small check per endpoint, for example `require_role("ta", "admin")` | Three fixed roles do not need a permissions framework. Every rule is enforced on the server. |
| Invite and reset emails | Django `send_mail` over the TA team's SMTP account, with text templates in `backend/templates/emails` | Same email setup as reminder emails in module 002. |

## Frontend choices

| Need | Choice | Reason |
|------|--------|--------|
| Login, set-password and reset pages | React Hook Form + Zod with shadcn/ui `Form`, `Input` and `Button`; Zod repeats the password rule for instant feedback | Clear errors while typing; the server still decides. |
| Current user and role | `GET /api/auth/me` loaded once with TanStack Query | The app knows the role to pick menus and routes. |
| Protected routes | React Router route guards by role | Hides screens a role cannot use. Only a convenience: the API enforces every permission. |
| Being signed out | A shared API client in `lib/api.ts` that sends the CSRF header and sends the user to the login page on any 401 | Idle logout, midnight logout and deactivation all end up on the login page the same way. |
| Logout button | `POST /api/auth/logout`, then clear the TanStack Query cache | No data from the previous user stays in the browser. |
| TA member accounts (admin) | shadcn/ui `Table` with add in a `Dialog`, a deactivate/reactivate switch, and a "send reset link" action | Covers FR-006 and admin-sent reset links. |

## Not used, and why

- No external identity provider (OAuth, SSO): the requirements ask for email and password.
- No JWT or tokens in local storage: session cookies are simpler, end at once on logout or deactivation, and cannot be read by page scripts.
- No two-factor login: not in the requirements; add it if security needs grow.

## Additional decisions (made during planning)

| Need | Choice | Reason |
|------|--------|--------|
| Cancelling earlier links when a new one is sent (FR-013, US3 scenario 5) | A `link_version` integer on the account, incremented whenever an invite or reset link is sent and when a password is set; the token generator in `backend/accounts/tokens.py` adds it to the token hash | Django's token stays valid until the password, last login or email changes, so sending a second reset link to an account that already has a password would not cancel the first one. One integer column fixes that. |
| CSRF on public endpoints | Django's `csrf_protect` on `login`, `password-reset` and `password-set` | Django Ninja checks CSRF only for cookie-authenticated endpoints; these three run without a session. |
| Serving the built frontend in production | WhiteNoise serves `frontend/dist` assets; a catch-all Django view returns `index.html` for non-`/api` paths | Django does not serve static files in production by itself; WhiteNoise is the standard small option and keeps API and app on one origin. |
| Testing time-based rules (lockout, idle, midnight, link expiry) | `unittest.mock.patch` on `django.utils.timezone.now` and on the token generator's `_now` | No extra time-freezing package needed. |
