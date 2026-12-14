# Implementation Plan: Interview Timer & Extensions

**Branch**: `002-interview-timer` | **Spec**: [spec.md](./spec.md)

## Summary

A TA member starts the interview on a waiting visit that has an interviewer. The portal records the start time and sets the current limit to start + 2 hours. A background worker checks every 15 seconds for visits still in interview whose limit has passed. For each one it either applies an extension (limit + 15 minutes, reminder email to the candidate, `Reminder` row with sent/failed status) or, after the second extension, calls module 003's `checkout_visit` with "system" as who checked out. All timer state lives in PostgreSQL, so the timer keeps running with nobody signed in and survives restarts. The browser never decides when an extension or checkout happens.

## Technical Context

**Language/Version**: Python 3.12 (backend), TypeScript (frontend)

**Primary Dependencies**: Django 5.x, Django Ninja; React 18, TanStack Query, shadcn/ui

**Storage**: PostgreSQL 16. New fields on `Visit` (`limit_at`, `extensions_used`); this module also writes `interview_started_at`, created by module 001 and a new `Reminder` table. See [data-model.md](./data-model.md).

**Testing**: pytest + pytest-django, only for the high-risk timer, extension and auto-checkout logic. No frontend tests for this module.

**Target Platform**: Linux server: the Django web process plus one worker process (`python manage.py run_timer_worker`).

**Project Type**: Web application (Django JSON API + React single-page app).

**Performance Goals**: Reminder emails within 1 minute of a limit (SC-001); automatic checkout within 1 minute of start + 2h30m (SC-002). A 15-second poll leaves room for a slow SMTP call.

**Constraints**: Database time (`now()`) is the only clock. No visit ever gets more than 2 extensions (SC-003). A failed email never blocks or delays the extension (FR-012). If a person checks the visit out first, the worker does nothing for it.

**Scale/Scope**: One office; a few dozen open visits at a time. One endpoint, one model, one management command, one frontend button.

## Constitution Check

No constitution has been ratified (`.specify/memory/constitution.md` is still the unfilled template), so no gates apply. Run `/speckit-constitution` to define project principles, then re-check this plan.

## Project Structure

### Documentation (this feature)

```text
specs/002-interview-timer/
├── spec.md
├── research.md
├── plan.md              # This file
├── data-model.md
├── quickstart.md
├── contracts/
│   └── api.md
└── tasks.md
```

### Source Code (repository root)

Only the files this module creates or changes are listed. Project setup is owned by module 006.

```text
backend/
├── portal/
│   ├── settings.py                  # add interview_timer to INSTALLED_APPS; EMAIL_TIMEOUT
│   └── api.py                       # mount interview_timer router
├── visits/
│   ├── models.py                    # Visit: add limit_at, extensions_used (interview_started_at comes from 001)
│   └── migrations/
│       └── 0002_visit_interview_timer.py   # number follows 001's last migration
├── interview_timer/
│   ├── __init__.py
│   ├── apps.py
│   ├── models.py                    # Reminder
│   ├── migrations/
│   │   └── 0001_initial.py
│   ├── services.py                  # start_interview, process_next_due_visit, constants
│   ├── emails.py                    # send_reminder
│   ├── api.py                       # POST /api/visits/{id}/start
│   ├── management/
│   │   └── commands/
│   │       └── run_timer_worker.py
│   └── tests/
│       ├── conftest.py
│       ├── test_start.py
│       ├── test_extension.py
│       └── test_auto_checkout.py
└── templates/
    └── emails/
        └── reminder.txt

frontend/
└── src/
    └── features/
        └── interview-timer/
            ├── api.ts                       # useStartInterview mutation
            └── components/
                └── StartInterviewButton.tsx # rendered by 004 on waiting rows
```

Used from other modules, not changed here: `backend/accounts/` (`require_role`, `django_auth`), `backend/checkout/services.py` (`checkout_visit`), `frontend/src/lib/api.ts`, `frontend/src/components/ui/`. The live view (module 004) reads `limit_at`, `extensions_used` and failed `Reminder` rows and renders the extension and "reminder not delivered" badges; this module does not render them.

**Structure Decision**: Web application layout from the shared design: Django apps under `backend/`, feature folders under `frontend/src/features/`. Timer code lives in the `interview_timer` app; its fields stay on the `Visit` model in `backend/visits/models.py`, added by a migration in `backend/visits/migrations/`.
