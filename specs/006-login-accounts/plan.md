# Implementation Plan: Login & Accounts

**Branch**: `006-login-accounts` | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/006-login-accounts/spec.md`, technical decisions in [research.md](./research.md).

## Summary

Module 006 gives the portal its users: three roles (admin, TA member, interviewer), email and password sign-in with a 15-minute lockout after 5 wrong passwords, invite and reset links that expire after 24 hours or one use, a logout button, automatic logout after 2 hours idle and at office midnight, and admin management of TA member accounts. Admins are created only with the `create_admin` management command.

The technical approach uses Django's own auth: a custom `Account` user model with email as the login, server-side sessions checked by Django Ninja's `django_auth`, a small authentication backend for the lockout, `PasswordResetTokenGenerator` for invite and reset links, and one middleware for idle and midnight logout. The React frontend has a shared API client that sends the CSRF header and sends the user to the login page on any 401.

This module also sets up the whole project: `backend/` (Django, Django Ninja, PostgreSQL settings, NinjaAPI), `frontend/` (Vite, React, Tailwind CSS, shadcn/ui, TanStack Query, React Router), the development proxy, lint and format tools, the API client, the app shell and the role guards. Modules 001 to 005 depend on Phase 1 and Phase 2 of this plan and do not repeat that work.

## Technical Context

**Language/Version**: Python 3.12 (backend), TypeScript with React 18 (frontend)

**Primary Dependencies**: Django 5.x, Django Ninja, psycopg 3, argon2-cffi, WhiteNoise; Vite, Tailwind CSS, shadcn/ui, TanStack Query, TanStack Table, React Router, React Hook Form, Zod

**Storage**: PostgreSQL 16 (accounts table, Django database sessions)

**Testing**: pytest + pytest-django (backend); Vitest + React Testing Library (frontend, configured here for other modules). Tests in this module cover only the high-risk logic: lockout, session end (idle, midnight, deactivation, password reset), reset requests not revealing accounts, and link expiry and one-time use.

**Target Platform**: Linux server running Django (API and built frontend on one origin) plus one worker process (`run_timer_worker`, module 002); desktop browsers on front-desk machines

**Project Type**: Web application (Django JSON API + React single-page app)

**Performance Goals**: Sign-in in under 30 seconds end to end (SC-001); invite and reset emails sent within 2 minutes (SC-002); a deactivated user loses access within 5 seconds (SC-004)

**Constraints**: Same origin for API and app (no CORS); session cookie only, no tokens in browser storage; all times stored in UTC and shown in the office time zone (`TIME_ZONE`); live view fetches (all sent with `X-Background-Poll: 1`, including the first) must not count as activity

**Scale/Scope**: One office; tens of TA members and interviewers; 3 roles; 12 API endpoints and 5 screens in this module

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

No constitution has been ratified: `.specify/memory/constitution.md` is still the unfilled template. No gates apply. Run `/speckit-constitution` to define project principles, then re-check this plan against them.

## Project Structure

### Documentation (this feature)

```text
specs/006-login-accounts/
├── plan.md              # This file
├── research.md          # Technical decisions
├── data-model.md        # Account, links, session rules
├── quickstart.md        # Bootstrap and validation scenarios
├── contracts/
│   └── api.md           # Endpoints, CSRF flow, X-Background-Poll rule
└── tasks.md             # Task list
```

### Source Code (repository root)

The full layout is shown because this module creates the project. Files owned by this module are marked `(006)`; the others are created by the module named.

```text
backend/
├── manage.py                                  (006)
├── pyproject.toml                             (006) dependencies, pytest and ruff config
├── portal/
│   ├── settings.py                            (006) PostgreSQL, TIME_ZONE, auth, sessions, email, static files
│   ├── urls.py                                (006) /api and the built frontend
│   ├── api.py                                 (006) NinjaAPI; mounts every app router
│   └── wsgi.py                                (006)
├── accounts/                                  (006)
│   ├── models.py                              Account (custom user model)
│   ├── migrations/
│   ├── auth_backend.py                        email login + lockout
│   ├── middleware.py                          idle and midnight session end
│   ├── validators.py                          "a letter and a number" password rule
│   ├── permissions.py                         require_role(...)
│   ├── tokens.py                              invite/reset link token generator
│   ├── services.py                            create_account, send_invite, send_reset, set_active
│   ├── emails.py                              invite and reset email sending
│   ├── api.py                                 auth, ta-members and accounts routers
│   ├── schemas.py                             request/response schemas
│   ├── management/commands/create_admin.py
│   └── tests/
├── visits/                                    (001) Candidate, Visit; interviewer list and check-in endpoints
├── interview_timer/                           (002) Reminder; services.py; emails.py; management/commands/run_timer_worker.py
├── checkout/                                  (003) services.py (checkout_visit); api.py
├── live_view/                                 (004) queries.py; api.py
├── history/                                   (005) queries.py; api.py; schemas.py
└── templates/emails/
    ├── invite.txt                             (006)
    ├── reset.txt                              (006)
    └── reminder.txt                           (002)

frontend/
├── package.json                               (006)
├── vite.config.ts                             (006) Tailwind plugin, /api proxy, Vitest
├── tsconfig.json                              (006)
├── components.json                            (006) shadcn/ui config
├── eslint.config.js                           (006)
├── index.html                                 (006)
└── src/
    ├── main.tsx                               (006)
    ├── App.tsx                                (006) QueryClientProvider + RouterProvider
    ├── router.tsx                             (006) routes and role guards; other modules add routes
    ├── index.css                              (006) Tailwind
    ├── lib/
    │   ├── api.ts                             (006) fetch wrapper: CSRF header, background flag, 401 -> /login
    │   ├── queryClient.ts                     (006)
    │   └── time.ts                            (006) office-time formatting
    ├── components/
    │   ├── ui/                                (006) shadcn/ui components
    │   └── layout/
    │       ├── AppShell.tsx                   (006) header, nav, logout button
    │       ├── nav.ts                         (006) nav items by role; other modules add entries
    │       └── RequireRole.tsx                (006) route guard
    └── features/
        ├── accounts/                          (006)
        │   ├── api.ts                         TanStack Query hooks
        │   ├── pages/                         LoginPage, SetPasswordPage, ResetPasswordPage, TaMembersPage
        │   └── components/                    AddTaMemberDialog
        ├── checkin/                           (001)
        ├── interview-timer/                   (002)
        ├── checkout/                          (003)
        ├── live-view/                         (004)
        └── history/                           (005)
```

**Structure Decision**: Web application with `backend/` (one Django project `portal`, one Django app per module) and `frontend/` (one Vite React app, one folder per module under `src/features/`). This module creates both projects, the `accounts` app, the shared settings, `portal/api.py`, the API client, the app shell and the router. Each other module creates its own Django app and feature folder, registers its app in `INSTALLED_APPS`, mounts its router in `backend/portal/api.py`, and adds its routes to `frontend/src/router.tsx` and nav entries to `frontend/src/components/layout/nav.ts`.

### Interfaces this module provides to other modules

- `accounts.services.create_account(email, name, role)`: creates an account with an unusable password and sends the invite after commit. Module 001 uses it when an interviewer is added.
- `accounts.services.send_invite(account)`: emails a new set-password link and cancels earlier ones. Used by module 001 when an interviewer is added (through `create_account`) and after an email edit, and behind `POST /api/accounts/{id}/resend-invite`.
- `accounts.services.send_reset(account)`: emails a reset link and cancels earlier ones. Behind `POST /api/auth/password-reset` and `POST /api/accounts/{id}/send-reset`.
- `accounts.services.set_active(account, active)`: used by module 001 for interviewer deactivate and reactivate.
- Link tokens keep Django's default `PasswordResetTokenGenerator` hash, which includes the email, so editing an interviewer's email in module 001 cancels unused invite and reset links.
- `backend/portal/api.py` maps Django Ninja's `ValidationError` to 400 (instead of the default 422) for every module.
- `accounts.permissions.require_role(request, *roles)`: raises 403 unless the signed-in account has one of the roles.
- `lib/api.ts` `apiFetch(path, { background: true })`: sends `X-Background-Poll: 1`; used by the module 004 poll.
- `useMe()` in `frontend/src/features/accounts/api.ts`: current account and role.

### Role access note

The FR-004 table in spec.md says interviewers get "No" for live view. This plan reads it as "no full live view": interviewers do call `GET /api/live-view` (module 004) and get only their own waiting and in-interview visits, without candidate email or phone. The interviewer nav in `frontend/src/components/layout/nav.ts` therefore includes the live view route, and the route guard allows all three roles on it.

### Settings set at portal setup

Read from environment variables in `backend/portal/settings.py`: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `OFFICE_TIME_ZONE` (becomes `TIME_ZONE`), `DEFAULT_FROM_EMAIL` (TA team address), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_BACKEND` (console backend in development), `PORTAL_BASE_URL` (used to build links in emails).
