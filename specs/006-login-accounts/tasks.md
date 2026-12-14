---

description: "Task list for module 006 Login & Accounts, including whole-project setup"
---

# Tasks: Login & Accounts

**Input**: Design documents from `specs/006-login-accounts/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md)

**Tests**: Only for the high-risk logic named in the shared design: lockout, session end (idle, midnight, deactivation, password reset), reset requests not revealing accounts, and link expiry and one-time use. Each test task comes before the implementation it covers and must fail first.

**Organization**: Phase 1 and Phase 2 set up the whole portal and are the prerequisite for every module (001 to 005 say "Depends on 006 Phase 1-2"). Then one phase per user story of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md (US1 to US5)

## Path Conventions

Web application: `backend/` (Django project `portal`, app `accounts`) and `frontend/` (Vite React app), as in plan.md.

---

## Phase 1: Setup (Whole Project)

**Purpose**: Create `backend/` and `frontend/` with their tools. No module logic.

- [ ] T001 Create `backend/pyproject.toml` with Python 3.12, dependencies Django 5.x, django-ninja, psycopg[binary], argon2-cffi, whitenoise, an optional `dev` group with pytest, pytest-django and ruff, plus `[tool.pytest.ini_options]` (`DJANGO_SETTINGS_MODULE = "portal.settings"`) and `[tool.ruff]` sections
- [ ] T002 Create the Django project `portal` in `backend/` (`backend/manage.py`, `backend/portal/settings.py`, `backend/portal/urls.py`, `backend/portal/wsgi.py`) and the `accounts` app in `backend/accounts/` (with `backend/accounts/tests/__init__.py`)
- [ ] T003 Configure `backend/portal/settings.py` from environment variables as listed in plan.md "Settings set at portal setup": `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, PostgreSQL `DATABASES` (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`), `TIME_ZONE` from `OFFICE_TIME_ZONE`, `USE_TZ = True`, `INSTALLED_APPS` with `accounts`, `TEMPLATES` `DIRS` set to `backend/templates`
- [ ] T004 [P] Create the frontend with the Vite React TypeScript template: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`, `frontend/index.html`, `frontend/src/main.tsx`
- [ ] T005 Add Tailwind CSS through its Vite plugin in `frontend/vite.config.ts` and `frontend/src/index.css` (depends on T004)
- [ ] T006 Initialise shadcn/ui (`frontend/components.json`) and add the `button`, `input`, `label`, `form`, `table`, `dialog`, `switch`, `alert` and `sonner` components under `frontend/src/components/ui/` (depends on T005)
- [ ] T007 [P] Install @tanstack/react-query, @tanstack/react-table, react-router-dom, react-hook-form, zod and @hookform/resolvers in `frontend/package.json` (depends on T004)
- [ ] T008 Add the development proxy (`/api` to `http://localhost:8000`) and the Vitest config (jsdom, `frontend/src/test/setup.ts` with React Testing Library) to `frontend/vite.config.ts` (depends on T005)
- [ ] T009 [P] Configure ESLint and Prettier in `frontend/eslint.config.js` and `frontend/.prettierrc`, with `lint` and `test` scripts in `frontend/package.json`
- [ ] T010 [P] Add `.gitignore` at the repository root (`.venv/`, `__pycache__/`, `node_modules/`, `frontend/dist/`, `.env`)
- [ ] T011 Serve the built frontend from Django: WhiteNoise middleware and `STATICFILES_DIRS` pointing at `frontend/dist` in `backend/portal/settings.py`, and a catch-all view returning `frontend/dist/index.html` for non-`/api` paths in `backend/portal/urls.py` (depends on T003)

**Checkpoint**: `python manage.py check` passes; `npm run dev` serves an empty page; `ruff check` and `npm run lint` run.

---

## Phase 2: Foundational (Blocking Prerequisites for All Modules)

**Purpose**: Account model, API, CSRF, session rules, email settings, API client, app shell and role guards.

**⚠️ CRITICAL**: No user story of any module can start until this phase is complete.

### Backend

- [ ] T012 Create the `Account` custom user model and its manager in `backend/accounts/models.py` with the fields and constraints of data-model.md `Account.email` (unique, lowercased on save, CHECK lowercase), `Account.name` (required), `Account.role` (CHECK `admin`/`ta`/`interviewer`), `Account.is_active`, `Account.password` (unusable by default), `Account.failed_login_count` (default 0, CHECK >= 0), `Account.locked_until`, `Account.created_at`, and `Account.link_version` (default 0); set `AUTH_USER_MODEL = "accounts.Account"` in `backend/portal/settings.py`
- [ ] T013 Generate the initial migration `backend/accounts/migrations/0001_initial.py` (depends on T012)
- [ ] T014 [P] Implement `LetterAndNumberValidator` in `backend/accounts/validators.py` and set `AUTH_PASSWORD_VALIDATORS` (`MinimumLengthValidator` with `min_length=8` plus the new validator) and `PASSWORD_HASHERS` (Argon2 first) in `backend/portal/settings.py` (data-model.md "Password rules")
- [ ] T015 [P] Implement `require_role(request, *roles)` raising `HttpError(403)` in `backend/accounts/permissions.py`
- [ ] T016 Create `backend/portal/api.py`: `NinjaAPI` with `auth=django_auth` by default, an exception handler mapping `ninja.errors.ValidationError` to 400 with `{"detail", "code": "validation", "errors"}`, and router mounting; route `api/` to it in `backend/portal/urls.py` (contracts/api.md "Conventions")
- [ ] T017 Add the auth router in `backend/accounts/api.py` with `GET /api/csrf` (public, `ensure_csrf_cookie`, 204) and `GET /api/auth/me` (`MeOut`: id, name, email, role, office_time_zone) with `MeOut` in `backend/accounts/schemas.py`; mount it in `backend/portal/api.py` (depends on T016)
- [ ] T018 Write the failing session test in `backend/accounts/tests/test_session_expiry.py`: idle more than 2 hours gives 401; `last_activity` before the last office midnight gives 401 even when less than 2 hours old; a request with `X-Background-Poll: 1` does not update `last_activity`; a normal request does; setting `is_active = false` gives 401 on the next request (mock `django.utils.timezone.now`)
- [ ] T019 Implement the session middleware in `backend/accounts/middleware.py` (idle 2 hours, office midnight, `X-Background-Poll` rule, `last_activity` in Unix seconds, per data-model.md "Session") and register it after `AuthenticationMiddleware` in `backend/portal/settings.py`; set `SESSION_COOKIE_AGE = 86400` and `SESSION_COOKIE_SAMESITE = "Lax"` (depends on T018)
- [ ] T020 [P] Add email settings to `backend/portal/settings.py`: `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`, `PORTAL_BASE_URL`, and `PASSWORD_RESET_TIMEOUT = 86400` (data-model.md "Invite and reset links")
- [ ] T021 Implement the link token generator in `backend/accounts/tokens.py`: subclass Django's default `PasswordResetTokenGenerator`, keep its hash (password, last login, email, timestamp) and add data-model.md `Account.link_version`
- [ ] T022 [P] Write the email templates `backend/templates/emails/invite.txt` and `backend/templates/emails/reset.txt` (name, link, "valid for 24 hours")
- [ ] T023 Implement `send_invite(account)` and `send_reset(account)` in `backend/accounts/emails.py` and `backend/accounts/services.py`: increment `Account.link_version`, build `PORTAL_BASE_URL/set-password?uid=&token=`, `send_mail` from `DEFAULT_FROM_EMAIL` inside `transaction.on_commit`; skip inactive accounts (depends on T020, T021, T022)
- [ ] T024 Implement `create_account(email, name, role)` (unusable password, 409 `email_taken` conflict on duplicate `Account.email`, calls `send_invite`) and `set_active(account, active)` (refuses `role = admin`) in `backend/accounts/services.py` (depends on T023)
- [ ] T025 Implement the `create_admin` management command in `backend/accounts/management/commands/create_admin.py`: prompts for email, name and password (getpass), runs the password validators, refuses an existing email, creates `role = admin`

### Frontend

- [ ] T026 [P] Implement `apiFetch` in `frontend/src/lib/api.ts`: `credentials: "same-origin"`, JSON body, `X-CSRFToken` from the `csrftoken` cookie on unsafe methods, `{ background: true }` adds `X-Background-Poll: 1`, error object with status/code/detail/errors, and on 401 clears the query cache and navigates to `/login?next=<path>` (except on public pages)
- [ ] T027 [P] Create the shared `QueryClient` in `frontend/src/lib/queryClient.ts`
- [ ] T028 [P] Implement office-time formatting helpers in `frontend/src/lib/time.ts` using `Intl.DateTimeFormat` with the `office_time_zone` from `GET /api/auth/me`
- [ ] T029 Add `useMe()` (`GET /api/auth/me`, no retry on 401) in `frontend/src/features/accounts/api.ts` (depends on T026)
- [ ] T030 Create the nav items by role in `frontend/src/components/layout/nav.ts` (interviewers included for the live view route, see plan.md "Role access note") and `AppShell` (header with user name, nav from `nav.ts`, `<Outlet />`) in `frontend/src/components/layout/AppShell.tsx` (depends on T029)
- [ ] T031 Implement the route guard `RequireRole` in `frontend/src/components/layout/RequireRole.tsx`: loading state, redirect to `/login?next=` when not signed in, a "not allowed" message when the role is not listed (depends on T029)
- [ ] T032 Create `frontend/src/router.tsx` (protected `AppShell` tree with `/` redirecting to `/live-view`, public routes added by stories) and `frontend/src/App.tsx` (`QueryClientProvider` + `RouterProvider`); call `GET /api/csrf` before first render in `frontend/src/main.tsx` (depends on T027, T030, T031)

**Checkpoint**: `pytest accounts/tests/test_session_expiry.py` passes; `create_admin` works; `GET /api/auth/me` returns 401 without a session; the app redirects to `/login`. Other modules can start.

---

## Phase 3: User Story 1 - Sign in and out (Priority: P1) 🎯 MVP

**Goal**: Users sign in with email and password, with a 15-minute lockout after 5 wrong passwords, and log out with a button.

**Independent Test**: quickstart.md section 2.

### Tests for User Story 1

- [ ] T033 [US1] Write the failing lockout test in `backend/accounts/tests/test_lockout.py`: 5 wrong passwords lock the account for 15 minutes and the right password is then refused with `locked`; the lock ends after 15 minutes (mocked clock); a successful sign-in resets the count; unknown email, wrong password and deactivated account all return the same 401 `invalid_credentials` body

### Implementation for User Story 1

- [ ] T034 [US1] Implement the authentication backend in `backend/accounts/auth_backend.py` (subclass of `ModelBackend`; lowercase email lookup; `select_for_update`; transitions of data-model.md "Lockout" on `Account.failed_login_count` and `Account.locked_until`) and set `AUTHENTICATION_BACKENDS` in `backend/portal/settings.py` (depends on T033)
- [ ] T035 [US1] Add `LoginIn` to `backend/accounts/schemas.py` and `POST /api/auth/login` (public, `csrf_protect`, sets `last_activity`, returns `MeOut`, 401 `invalid_credentials` or `locked`) and `POST /api/auth/logout` (204) to `backend/accounts/api.py` (depends on T034)
- [ ] T036 [P] [US1] Add `useLogin()` and `useLogout()` mutations in `frontend/src/features/accounts/api.ts` (logout clears the query cache)
- [ ] T037 [US1] Build `frontend/src/features/accounts/pages/LoginPage.tsx` with React Hook Form + Zod (email, password), generic and locked messages, a link to `/reset-password`, redirect to `next` or `/` after sign-in; register the public `/login` route in `frontend/src/router.tsx` (depends on T036)
- [ ] T038 [US1] Add the logout button to `frontend/src/components/layout/AppShell.tsx` (calls `useLogout`, then navigates to `/login`) (depends on T036)

**Checkpoint**: Sign-in, lockout and logout work; every portal page needs a session.

---

## Phase 4: User Story 2 - Automatic logout (Priority: P1)

**Goal**: Sessions end after 2 hours idle and at office midnight; background polls do not keep them alive.

**Independent Test**: quickstart.md section 3.

The server rules are implemented in Phase 2 (T018, T019) because every module depends on them. This phase covers the user-facing part.

- [ ] T039 [US2] In `frontend/src/lib/api.ts`, when a 401 arrives while a user was signed in (cached `me` present), redirect to `/login?expired=1&next=<path>` instead of `/login?next=<path>`
- [ ] T040 [US2] Show "Your session has ended. Please sign in again." on `frontend/src/features/accounts/pages/LoginPage.tsx` when `expired=1` is present (depends on T039)

**Checkpoint**: An idle or past-midnight session lands on the login page with the notice on the next action or poll.

---

## Phase 5: User Story 3 - Invite and set a password (Priority: P1)

**Goal**: New accounts get an invite link that sets the password; links expire after 24 hours or one use; resending cancels earlier links.

**Independent Test**: quickstart.md section 4.

### Tests for User Story 3

- [ ] T041 [US3] Write the failing link test in `backend/accounts/tests/test_password_links.py`: a valid link sets the password once and a second use returns 400 `invalid_link`; a link older than 24 hours returns `invalid_link` (patch the generator's `_now`); after `send_invite` again the earlier link returns `invalid_link`; after the account's email changes the link returns `invalid_link`; an inactive account's link returns `invalid_link`; weak passwords return 400 `password_rules`; setting a password clears `failed_login_count` and `locked_until`

### Implementation for User Story 3

- [ ] T042 [US3] Add `PasswordSetIn` to `backend/accounts/schemas.py` and `POST /api/auth/password-set` (public, `csrf_protect`; checks uid, token and `is_active`; runs validators; sets the password; clears data-model.md `Account.failed_login_count` and `Account.locked_until`; increments `Account.link_version`) to `backend/accounts/api.py` (depends on T041)
- [ ] T043 [US3] Add an accounts router with `POST /api/accounts/{id}/resend-invite` (admin for `ta`, admin or TA for `interviewer`; 404 for admins; 409 `has_password` or `inactive`; calls `send_invite`) in `backend/accounts/api.py` and mount it in `backend/portal/api.py`
- [ ] T044 [P] [US3] Add `usePasswordSet()` and `useResendInvite()` in `frontend/src/features/accounts/api.ts`
- [ ] T045 [US3] Build `frontend/src/features/accounts/pages/SetPasswordPage.tsx` (reads `uid` and `token`; new password and confirm with the Zod rule of data-model.md "Password rules"; shows the rules on error and "This link has expired" for `invalid_link`; links to `/login` on success) and register the public `/set-password` route in `frontend/src/router.tsx` (depends on T044)

**Checkpoint**: An invited user can set a password and sign in; old and used links fail.

---

## Phase 6: User Story 4 - Admin manages TA member accounts (Priority: P1)

**Goal**: Admins add, deactivate and reactivate TA members; no admin management and no deletion in the portal.

**Independent Test**: quickstart.md section 5. Session end on deactivation is covered by T018.

- [ ] T046 [US4] Add `TaMemberIn` and `TaMemberOut` (id, name, email, is_active, has_password, created_at) to `backend/accounts/schemas.py`
- [ ] T047 [US4] Add the `ta-members` router (admin only via `require_role`) to `backend/accounts/api.py`: `GET /api/ta-members`, `POST /api/ta-members` (`create_account(role="ta")`, 409 `email_taken` for any existing data-model.md `Account.email`), `POST /api/ta-members/{id}/deactivate` and `/reactivate` (`set_active`, 404 if not a TA member); mount it in `backend/portal/api.py` (depends on T046)
- [ ] T048 [P] [US4] Add `useTaMembers()`, `useAddTaMember()` and `useSetTaMemberActive()` in `frontend/src/features/accounts/api.ts`
- [ ] T049 [P] [US4] Build `frontend/src/features/accounts/components/AddTaMemberDialog.tsx` (shadcn `Dialog`, React Hook Form + Zod for name and email, shows `email_taken`)
- [ ] T050 [US4] Build `frontend/src/features/accounts/pages/TaMembersPage.tsx` (TanStack Table with name, email, status, "invite pending"; active switch; "Resend invite" when no password; no delete action) and register the admin-only `/ta-members` route in `frontend/src/router.tsx` and the admin nav entry in `frontend/src/components/layout/nav.ts` (depends on T048, T049)

**Checkpoint**: An admin can add, deactivate and reactivate TA members; a TA member gets 403 on these endpoints.

---

## Phase 7: User Story 5 - Reset a forgotten password (Priority: P2)

**Goal**: Users request a reset link from the login page without learning whether an email has an account; admins can send reset links.

**Independent Test**: quickstart.md section 6.

### Tests for User Story 5

- [ ] T051 [US5] Write the failing reset test in `backend/accounts/tests/test_password_reset_request.py`: `POST /api/auth/password-reset` returns the same status and body for an unknown email, a deactivated account and an active account, and sends an email only for the active one; after a password is set through a reset link, every existing session of that account gets 401; `POST /api/accounts/{id}/send-reset` returns 403 for a TA member caller, 404 for an admin target and 409 `inactive` for a deactivated target

### Implementation for User Story 5

- [ ] T052 [US5] Add `POST /api/auth/password-reset` (public, `csrf_protect`, constant 200 body, calls `send_reset` only for an active account) and `POST /api/accounts/{id}/send-reset` (admin; 404 for admins; 409 `inactive`) to `backend/accounts/api.py` (depends on T051)
- [ ] T053 [P] [US5] Add `usePasswordReset()` and `useSendReset()` in `frontend/src/features/accounts/api.ts` (`useSendReset` is also used by the module 001 interviewer list)
- [ ] T054 [US5] Build `frontend/src/features/accounts/pages/ResetPasswordPage.tsx` (email field, shows the constant message after submit) and register the public `/reset-password` route in `frontend/src/router.tsx` (depends on T053)
- [ ] T055 [US5] Add the "Send reset link" row action to `frontend/src/features/accounts/pages/TaMembersPage.tsx` (depends on T053)

**Checkpoint**: All five stories work on their own.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T056 [P] Production security settings in `backend/portal/settings.py` when `DEBUG` is off: `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_PROXY_SSL_HEADER`, refuse to start without `DJANGO_SECRET_KEY`
- [ ] T057 [P] Run `ruff check`, `ruff format` in `backend/` and `npm run lint`, `prettier --write src` in `frontend/`; fix findings
- [ ] T058 Run every scenario in `specs/006-login-accounts/quickstart.md` and the full `pytest accounts` suite

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: no dependencies.
- **Phase 2 Foundational**: depends on Phase 1. Blocks every user story here and every module 001 to 005.
- **US1 (Phase 3)**: depends on Phase 2. Needed to sign in at all, so it comes first in practice.
- **US2 (Phase 4)**: depends on US1 (edits `LoginPage.tsx`).
- **US3 (Phase 5)**: depends on Phase 2. Testing it end to end needs US1 (sign in after setting the password).
- **US4 (Phase 6)**: depends on Phase 2; its "Resend invite" button uses `useResendInvite` from US3 (T044).
- **US5 (Phase 7)**: depends on US3 (`password-set` endpoint, `SetPasswordPage`) and US4 (T055 edits `TaMembersPage.tsx`).
- **Polish (Phase 8)**: after the stories you plan to ship.

### Other modules

- Module 001 needs Phase 2 (`create_account`, `send_invite`, `set_active`) and US3 (`password-set`) for invited interviewers to sign in, and `useSendReset`/`useResendInvite` (T044, T053) for its interviewer list actions.
- Module 004 uses `apiFetch(..., { background: true })` (T026) for every live view fetch.

### Within Each User Story

- Test task first, and it must fail before the implementation.
- Schemas before endpoints; endpoints before frontend hooks are used in pages.
- Same-file tasks run in order: `backend/accounts/api.py` (T017, T035, T042, T043, T047, T052), `backend/portal/settings.py`, `frontend/src/features/accounts/api.ts`, `frontend/src/router.tsx`.

### Parallel Opportunities

- Phase 1: T004 alongside T001 to T003; T007, T009, T010 once T004 exists.
- Phase 2: T014, T015, T020, T022 together; frontend T026, T027, T028 alongside all backend tasks.
- Once Phase 2 is done, backend work on US1, US3 and US4 can run in parallel with frontend work on the same stories, keeping same-file order.

---

## Parallel Example: Phase 2

```text
Task: "T014 Implement LetterAndNumberValidator in backend/accounts/validators.py"
Task: "T015 Implement require_role in backend/accounts/permissions.py"
Task: "T022 Write backend/templates/emails/invite.txt and reset.txt"
Task: "T026 Implement apiFetch in frontend/src/lib/api.ts"
Task: "T027 Create QueryClient in frontend/src/lib/queryClient.ts"
Task: "T028 Implement office-time helpers in frontend/src/lib/time.ts"
```

## Parallel Example: User Story 4

```text
Task: "T048 Add TA member hooks in frontend/src/features/accounts/api.ts"
Task: "T049 Build AddTaMemberDialog in frontend/src/features/accounts/components/AddTaMemberDialog.tsx"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 (project setup, session rules). Other modules can start here.
2. US1: an admin created with `create_admin` signs in and out.
3. **Stop and validate** with quickstart.md sections 1 and 2.

### Incremental Delivery

1. Setup + Foundational: foundation ready for all modules.
2. US1: sign-in (MVP).
3. US2: session-ended notice (server rules already active).
4. US3: invites, so module 001 interviewers and TA members can get passwords.
5. US4: TA member management.
6. US5: password reset.

### Parallel Team Strategy

1. The team completes Phase 1 and Phase 2 together.
2. Then one developer on backend US1/US3/US4 endpoints, one on the matching pages, while other modules start their own Phase 3.

---

## Notes

- `[P]` tasks touch different files and depend on no unfinished task.
- `Account.link_version` (T012, T021, T023, T042) cancels earlier invite and reset links (FR-013); see research.md "Additional decisions".
- The API enforces every permission; route guards only hide screens.
