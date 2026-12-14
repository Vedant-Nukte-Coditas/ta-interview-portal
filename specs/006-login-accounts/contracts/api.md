# API Contract: Login & Accounts

All endpoints are JSON under `/api`, served by the NinjaAPI in `backend/portal/api.py`; this module's routers are in `backend/accounts/api.py` and schemas in `backend/accounts/schemas.py`. Field rules are in [data-model.md](../data-model.md).

## Conventions

- Authentication: Django session cookie (`sessionid`), checked by Django Ninja `django_auth`. Endpoints marked "public" have `auth=None`.
- Status codes: 200/201/204 success; 400 validation; 401 not signed in (or session ended); 403 wrong role; 404 not found; 409 conflict.
- Validation errors return 400, not Django Ninja's default 422: `backend/portal/api.py` registers an exception handler for `ninja.errors.ValidationError` that returns 400 with `code: "validation"` and the field `errors`. This applies to every module's endpoints.
- Error body: `{ "detail": "<message for the user>", "code": "<machine code>" }`. Validation errors on fields may add `"errors": { "<field>": ["<message>", ...] }`.
- Roles: `admin`, `ta`, `interviewer`. Role checks use `require_role` in `backend/accounts/permissions.py`.
- Live view access (module 004, listed here because the spec's role table covers it): admins and TA members get the full live view; interviewers also call `GET /api/live-view` but receive only their own waiting and in-interview visits, without candidate email or phone. The "No" for interviewers in the FR-004 "Live view" row of spec.md means "no full live view".

## CSRF flow

1. On start, the frontend calls `GET /api/csrf`. Django sets the `csrftoken` cookie (readable by page scripts).
2. For every `POST`, `PATCH`, `PUT` and `DELETE`, `frontend/src/lib/api.ts` reads the `csrftoken` cookie at request time and sends it as the `X-CSRFToken` header. Requests use `credentials: "same-origin"`.
3. Endpoints with `django_auth` get CSRF checking from Django Ninja. Public `POST` endpoints (`login`, `password-reset`, `password-set`) are wrapped with Django's `csrf_protect`, so they are checked too.
4. Django rotates the CSRF token at sign-in. Because the client reads the cookie on every request, no extra step is needed.
5. A missing or wrong token returns 403 with `code: "csrf_failed"`.

## X-Background-Poll rule

- Requests sent with header `X-Background-Poll: 1` are automatic: every `GET /api/live-view` fetch from module 004, including the first one when the page opens, and the repeats every 3 seconds.
- The session middleware still applies the idle, midnight and deactivation rules to them, so they return 401 once the session has ended.
- They do not update `last_activity`, so an open screen does not keep a session alive.
- The frontend sends the header only through `apiFetch(path, { background: true })`. User-triggered requests never send it.

## Endpoints

### GET /api/csrf

- Role: public
- Response 204, sets the `csrftoken` cookie.

### POST /api/auth/login

- Role: public (CSRF checked)
- Request: `{ "email": string, "password": string }` (email matched case-insensitively)
- 200: `{ "id": int, "name": string, "email": string, "role": "admin"|"ta"|"interviewer", "office_time_zone": string }`; starts a session and sets `last_activity`.
- 401 `invalid_credentials`: "Email or password is incorrect." Same response for unknown email, wrong password and deactivated account.
- 401 `locked`: "Too many wrong passwords. Try again after 15 minutes." Returned while `locked_until` is in the future, even with the right password.
- 400: missing fields.

### POST /api/auth/logout

- Role: any signed-in user
- 204: this session is deleted. Other sessions of the same account are not affected.
- 401 if the session has already ended (the frontend treats this the same as 204).

### GET /api/auth/me

- Role: any signed-in user
- 200: same body as login.
- 401 `not_authenticated` when there is no session or it has ended.

### POST /api/auth/password-reset

- Role: public (CSRF checked)
- Request: `{ "email": string }`
- 200 always: `{ "detail": "If an active account uses this email, a reset link has been sent to it." }`. The response is identical for an unknown email, a deactivated account and an active account (FR-011). A reset email is sent only when an active account of any role uses the email; earlier links for that account are cancelled.
- 400 only when `email` is missing or not an email address.

### POST /api/auth/password-set

Used by both invite and reset links.

- Role: public (CSRF checked)
- Request: `{ "uid": string, "token": string, "new_password": string }`
- 200: `{ "detail": "Password set. You can now sign in." }`. Sets the password, clears `failed_login_count` and `locked_until`, increments `link_version`. Every session of the account ends. The user is not signed in automatically.
- 400 `invalid_link`: "This link has expired. Ask for a new one." For a bad uid, bad token, token older than 24 hours, a used or cancelled link, or an inactive account.
- 400 `password_rules`: `errors.new_password` lists the failed rules ("at least 8 characters", "at least one letter and one number").

### GET /api/ta-members

- Role: admin
- 200: `[{ "id": int, "name": string, "email": string, "is_active": bool, "has_password": bool, "created_at": datetime }]`, ordered by name. Includes deactivated members.
- 403 for TA members and interviewers.

### POST /api/ta-members

- Role: admin
- Request: `{ "name": string, "email": string }`
- 201: the new TA member (same shape as a list item). Role is always `ta`, active, no password; an invite email is sent after commit.
- 400: missing name, invalid email.
- 409 `email_taken`: "This email already belongs to an account." (any role).
- 403 for other roles.

### POST /api/ta-members/{id}/deactivate

- Role: admin
- 200: the updated TA member. Every session of the account ends on its next request.
- 404 if `id` is not a TA member (admins and interviewers are not found here). Deactivating an already deactivated member returns 200.

### POST /api/ta-members/{id}/reactivate

- Role: admin
- 200: the updated TA member. The existing password works again.
- 404 if `id` is not a TA member.

### POST /api/accounts/{id}/send-reset

- Role: admin
- Request: none
- 204: reset email sent to the account; earlier links cancelled.
- 403 for other roles.
- 404 if the account does not exist or is an admin (admin passwords are not managed in the portal).
- 409 `inactive`: the account is deactivated; no email sent.

### POST /api/accounts/{id}/resend-invite

- Role: admin for a TA member; admin or TA member for an interviewer
- Request: none
- 204: new invite email with a 24-hour link; earlier links cancelled.
- 403 when a TA member targets a TA member, or for interviewers.
- 404 if the account does not exist or is an admin.
- 409 `has_password`: the account has already set a password (send a reset link instead).
- 409 `inactive`: the account is deactivated.

## Python interfaces for other modules

In `backend/accounts/services.py`:

- `create_account(email, name, role) -> Account`: creates an active account with an unusable password and calls `send_invite` after commit. Raises a conflict error (mapped to 409 `email_taken`) if the email exists. Module 001 calls it when an interviewer is added.
- `send_invite(account)`: increments `link_version` and emails a new 24-hour set-password link using `backend/templates/emails/invite.txt`, after commit. Behind `POST /api/accounts/{id}/resend-invite`; module 001 also calls it after an interviewer's email is edited while they have no password.
- `send_reset(account)`: the same with `backend/templates/emails/reset.txt`. Behind `POST /api/auth/password-reset` and `POST /api/accounts/{id}/send-reset`.
- `set_active(account, active)`: deactivates or reactivates a non-admin account. Module 001 uses it for interviewers.

Link tokens are made by Django's default `PasswordResetTokenGenerator` logic, whose hash includes the account's email. `backend/accounts/tokens.py` subclasses it only to add `link_version` and keeps the email in the hash, so when module 001 edits an interviewer's email, every unused invite or reset link sent to the old address stops working.

## Frontend routes (this module)

| Path | Access | Page |
|------|--------|------|
| `/login` | public | `frontend/src/features/accounts/pages/LoginPage.tsx` |
| `/set-password?uid&token` | public | `frontend/src/features/accounts/pages/SetPasswordPage.tsx` |
| `/reset-password` | public | `frontend/src/features/accounts/pages/ResetPasswordPage.tsx` |
| `/ta-members` | admin | `frontend/src/features/accounts/pages/TaMembersPage.tsx` |

Every other route is inside `AppShell` and requires a signed-in user (FR-001). A route guard only hides screens; the API enforces every permission.
