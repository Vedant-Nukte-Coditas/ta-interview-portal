# Implementation Plan: Visit Check-in

**Branch**: `001-visit-check-in` | **Spec**: [spec.md](./spec.md)

## Summary

TA members and admins check a candidate in by email, name, phone and role. The portal creates a `Visit` linked to a `Candidate` (identified by lowercase email), records the check-in time and the checking-in account, and leaves the visit in the derived status "waiting". A returning candidate's name and phone are pre-filled from their last visit. A PostgreSQL partial unique index on `visit(candidate) WHERE checked_out_at IS NULL` makes a second open visit impossible, and the API reports the collision as 409 "already on site".

The same module records the single interviewer on a waiting visit, using a guarded `UPDATE ... WHERE interview_started_at IS NULL AND checked_out_at IS NULL` so the interviewer locks once the interview starts. It also maintains the interviewer list. An interviewer is an `Account` with `role = interviewer` (module 006), so adding one creates the account in the same transaction and sends the invite after commit. Deactivation and reactivation toggle `is_active`. Nothing is ever deleted.

Technical choices are recorded in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (backend), TypeScript (frontend)

**Primary Dependencies**: Django 5.x, Django Ninja; React 18, Vite, Tailwind CSS + shadcn/ui, TanStack Query, TanStack Table, React Router, React Hook Form + Zod

**Storage**: PostgreSQL 16 (`Candidate` and `Visit` tables in `backend/visits/`; `Account` table owned by module 006)

**Testing**: pytest + pytest-django. Tests cover only the high-risk rule in this module: open-visit uniqueness, including concurrent check-ins

**Target Platform**: Linux server serving the Django API and the built frontend from one origin; desktop browsers for TA members

**Project Type**: Web application (Django JSON API + React single-page app)

**Performance Goals**: A TA member completes a check-in in under 1 minute (SC-001). Every request in this module is a single-row write or an indexed lookup

**Constraints**: At most one open visit per candidate, enforced by the database (SC-005). At most one interviewer per visit, enforced by a single foreign key column (SC-004). Interviewer changes are refused once the interview has started, enforced by a guarded update. Every endpoint is restricted to the `ta` and `admin` roles

**Scale/Scope**: One office. Two screens (check-in, interviewer list), one reusable "assign interviewer" component, eight endpoints

## Constitution Check

No constitution has been ratified: `.specify/memory/constitution.md` is still the unfilled template, so no gates apply. Run `/speckit-constitution` to define project principles, then re-check this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-visit-check-in/
├── plan.md              # This file
├── research.md          # Technology decisions
├── data-model.md        # Candidate and Visit (001 fields), Account usage
├── quickstart.md        # Validation scenarios
├── contracts/
│   └── api.md           # Endpoints owned by this module
└── tasks.md             # Task list
```

### Source Code (repository root)

```text
backend/
├── portal/
│   ├── settings.py              # add "visits" to INSTALLED_APPS (file owned by 006)
│   └── api.py                   # mount the visits router (file owned by 006)
└── visits/
    ├── __init__.py
    ├── apps.py
    ├── models.py                # Candidate, Visit (001 fields; 002 and 003 add theirs later)
    ├── schemas.py               # Ninja request/response schemas for this module
    ├── services.py              # check_in, assign_interviewer, add/update/activate interviewer
    ├── api.py                   # Ninja router: visits, candidates, interviewers endpoints
    ├── migrations/
    │   ├── __init__.py
    │   └── 0001_initial.py
    └── tests/
        ├── __init__.py
        └── test_open_visit_uniqueness.py

frontend/
└── src/
    ├── router.tsx                       # add /check-in and /interviewers (file owned by 006)
    ├── components/
    │   ├── ui/                          # shadcn/ui: form, input, table, dialog, switch, popover, command
    │   └── layout/AppShell.tsx          # nav entries for ta/admin (file owned by 006)
    └── features/checkin/
        ├── api.ts                       # TanStack Query hooks for this module's endpoints
        ├── pages/
        │   ├── CheckInPage.tsx
        │   └── InterviewersPage.tsx
        └── components/
            ├── CheckInForm.tsx
            ├── InterviewerPicker.tsx    # shadcn/ui Combobox (Popover + Command), active interviewers only
            ├── AssignInterviewer.tsx    # reused by module 004 on waiting rows
            ├── InterviewerTable.tsx
            └── InterviewerDialog.tsx    # add / edit
```

**Structure Decision**: Web application layout from the shared design: Django apps under `backend/`, React features under `frontend/src/features/`. This module owns `backend/visits/` and `frontend/src/features/checkin/`. It adds one line each to the shared files owned by module 006 (`settings.py`, `portal/api.py`, `router.tsx`, `AppShell.tsx`). Interviewer list endpoints live in `backend/visits/api.py` because the interviewer list is a view over `Account` rows with `role = interviewer`. No separate interviewer table exists.

## Dependencies on other modules

- **006 Login & Accounts** (must be done first, Phase 1-2): project setup, `Account` model, `django_auth` session auth, the role check for `ta`/`admin`, CSRF, the frontend shell, `src/lib/api.ts`, and `send_invite(account)` in `backend/accounts/services.py` (also behind `POST /api/accounts/{id}/resend-invite`), which this module calls after an interviewer is added. This module also relies on 006 for:
  - immediate logout of a deactivated interviewer: the session middleware returns 401 for inactive accounts;
  - invalidation of unused invite and reset links when an interviewer's email changes. Django's default token generator includes the email in its hash, so the links stop working without extra code if 006 uses it;
  - mapping Ninja validation errors to HTTP 400, as the shared API rules require.
- **002 Interview Timer**: owns `POST /api/visits/{id}/start`, which refuses a start without an interviewer (US2 scenario 2). The CHECK constraint `interview_started_at IS NOT NULL implies interviewer IS NOT NULL`, created here, backs that rule in the database. 002 must not require the interviewer to be active at start (edge case: an interviewer deactivated while assigned can still take the interview).
- **003 Visit Checkout**: checks out waiting candidates who leave ("left before the interview started").
- **004 Live View**: shows waiting visits and embeds `AssignInterviewer` from this module to record or replace the interviewer.

## Cross-module data note

The shared design says 001 creates `Visit` with its own fields, and 002 and 003 add theirs later. But the 001 rules depend on two columns that belong to later modules: open-visit uniqueness needs `checked_out_at`, and the interviewer lock needs `interview_started_at`. The 001 migration therefore creates both as nullable columns, which no 001 code writes. 002 and 003 add only their remaining fields. See [data-model.md](./data-model.md) and the decision appended to [research.md](./research.md). The 002 and 003 plans must not add these two columns again.
