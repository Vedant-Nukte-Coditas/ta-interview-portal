# Data Model: Login & Accounts

Source: the canonical data model in the shared design brief (Account) and [spec.md](./spec.md). Interviewers are not a separate table: an interviewer is an `Account` with `role = interviewer`. Module 001's interviewer list is a view over those accounts.

## Account

File: `backend/accounts/models.py`. Custom user model (`AUTH_USER_MODEL = "accounts.Account"`), built on Django's `AbstractBaseUser`. `USERNAME_FIELD = "email"`.

| Field | Type | Rules |
|-------|------|-------|
| `id` | big integer, primary key | |
| `email` | text (max 254) | Required. Unique. Stored lowercase (lowercased on save; CHECK `email = lower(email)`). The login name. |
| `name` | text (max 150) | Required, not blank. |
| `role` | text | One of `admin`, `ta`, `interviewer` (CHECK). Never changes after creation. |
| `is_active` | boolean | Default `true`. `false` = deactivated. |
| `password` | text (Django hash) | Unusable (`set_unusable_password`) until set through an invite link. Admins get a password from `create_admin`. |
| `last_login` | datetime, null | From `AbstractBaseUser`. Part of the link token (see below). |
| `failed_login_count` | integer | Default 0. CHECK `>= 0`. Wrong passwords in a row. |
| `locked_until` | datetime, null | Sign-in refused while `now < locked_until`. |
| `created_at` | datetime | Set on insert. |

Added for FR-013 (see [research.md](./research.md), "Cancelling earlier links"):

| Field | Type | Rules |
|-------|------|-------|
| `link_version` | integer | Default 0. Incremented each time an invite or reset link is sent and when a password is set. Part of the link token, so every earlier unused link stops working (FR-013). |

### Rules

- One account per email across all roles (FR-003). Adding a TA member or interviewer with an email that already exists is refused with 409.
- Admins are created only by `python manage.py create_admin` (FR-005). No endpoint creates, promotes, deactivates or deletes an admin; endpoints that take an account id refuse admin targets.
- No account is ever deleted (FR-007). Other tables reference `Account` with `on_delete=PROTECT`.
- `role` is set once. No endpoint accepts `role` on update.
- `has_password` (derived, not stored) = `password` is usable. Shown on lists as "invite pending" when false.
- All datetimes are stored in UTC (`USE_TZ = True`) and shown in the office time zone (`TIME_ZONE`).

### Activation states

```text
            create (TA member: 006 / interviewer: 001)
                          |
                          v
 [active, no password] --set password via invite link--> [active, has password]
        |      ^                                             |      ^
 deactivate  reactivate                              deactivate  reactivate
        v      |                                             v      |
 [inactive, no password]                            [inactive, has password]
```

- Deactivate: `is_active = false`. Every open session of the account stops working on its next request (Django's session auth calls the backend's `get_user`, which returns no user for inactive accounts), so the next API call returns 401. Sign-in is refused. No invite or reset link is sent, and an unused link no longer works.
- Reactivate: `is_active = true`. The existing password works again; the lockout state is unchanged (it expires on its own).
- Admin accounts are always active; deactivate and reactivate refuse them.

### Lockout

| State | Condition | Sign-in result |
|-------|-----------|----------------|
| Open | `locked_until` is null or in the past | Password is checked |
| Locked | `now < locked_until` | Refused with "locked" message, password not checked, count not changed |

Transitions (in `backend/accounts/auth_backend.py`, inside one transaction with `select_for_update` on the account row):

1. Wrong password while open: `failed_login_count += 1`. If it reaches 5: `locked_until = now + 15 minutes`, `failed_login_count = 0`.
2. Right password while open, account active: `failed_login_count = 0`, `locked_until = null`, sign-in succeeds.
3. Right password, account inactive: refused with the generic message; count not changed.
4. Unknown email: refused with the same generic message as a wrong password; nothing stored.
5. Password set through an invite or reset link: `failed_login_count = 0`, `locked_until = null`.

## Invite and reset links

No table. A link is `PORTAL_BASE_URL/set-password?uid=<uid>&token=<token>`, where `uid` is the base64-encoded account id and `token` comes from the generator in `backend/accounts/tokens.py`, a subclass of Django's `PasswordResetTokenGenerator`.

- Expiry: `PASSWORD_RESET_TIMEOUT = 86400` (24 hours) (FR-013).
- One use: the token hash includes the password hash, so setting a password makes the link invalid.
- Cancelling earlier links: the token hash includes `link_version`; sending a new invite or reset link increments it (FR-013, US3 scenario 5).
- Email change (module 001): the generator keeps Django's default `PasswordResetTokenGenerator` hash, which includes the account's email, so every unused link sent to the old address stops working. The subclass only adds `link_version`; it must not drop any default part of the hash.
- Sign-in: the token hash includes `last_login`, so signing in also ends unused links. This is Django's default behaviour and is acceptable.
- Invite and reset use the same generator and the same `POST /api/auth/password-set` endpoint. They differ only in email wording (`backend/templates/emails/invite.txt`, `backend/templates/emails/reset.txt`).
- Inactive accounts: no link is sent, and `password-set` refuses the link with the "expired" response.
- Resend invite is allowed only while the account has no usable password; otherwise 409 (use a reset link instead).
- Emails are sent with `send_mail` after the database transaction commits (`transaction.on_commit`), from `DEFAULT_FROM_EMAIL`.

### Password rules

Django `AUTH_PASSWORD_VALIDATORS`:

- `MinimumLengthValidator` with `min_length = 8`.
- `accounts.validators.LetterAndNumberValidator`: at least one letter and at least one digit.

The frontend repeats the same rule in Zod for instant feedback; the server decides.

## Session

Django database sessions (`django.contrib.sessions`). One session per signed-in device; sessions are independent.

| Session key | Meaning |
|-------------|---------|
| `_auth_user_id`, `_auth_user_backend`, `_auth_user_hash` | Set by Django `login()`. `_auth_user_hash` is derived from the password hash. |
| `last_activity` | Integer, Unix seconds (UTC) of the last user request. Set at sign-in. |

Rules, applied by `backend/accounts/middleware.py` (after `AuthenticationMiddleware`) on every request with a signed-in user:

| Rule | Condition | Effect |
|------|-----------|--------|
| Idle | `now - last_activity > 2 hours` (FR-016) | `logout(request)`; request continues as anonymous, so protected endpoints return 401 |
| Midnight | `last_activity` is before the most recent 00:00 in the office time zone (FR-017) | Same as idle |
| Background poll | Request header `X-Background-Poll: 1` | Rules above are checked, but `last_activity` is not updated |
| Activity | Any other request by a signed-in user | `last_activity = now` |
| Deactivation | `is_active = false` | Django returns no user for the session; 401 (FR-014) |
| Password set | Password hash changed | `_auth_user_hash` no longer matches; every session of the account ends (US5 scenario 3) |
| Logout | `POST /api/auth/logout` | This session only is deleted (FR-015) |

Sessions end on the first request after the condition is met; no scheduled job runs. Pages that poll (live view, every 3 seconds) see the 401 within one poll; other pages see it on the next action. Timers, reminders and automatic checkout (module 002) run in the worker and never use a session (FR-019).

`SESSION_COOKIE_AGE` is 24 hours as an upper bound; the idle and midnight rules end sessions much earlier. Cookies are `HttpOnly` (session), `SameSite=Lax`, and `Secure` in production.
