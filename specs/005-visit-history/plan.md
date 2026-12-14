# Implementation Plan: Visit History & Records

**Branch**: `005-visit-history` | **Spec**: [spec.md](./spec.md)

## Summary

TA members and admins look back at visits: a filtered, paged visit history (check-in date range, candidate, interviewer, role, outcome), a candidate history (all visits of one email, newest first) and an interviewer history (visits an interviewer took in a day or date range). A signed-in interviewer sees only their own checked-out visits, without candidate email or phone. A TA member or admin can correct candidate name, phone, role and interviewer on a checked-out visit; nothing else is editable and edits are not logged. There is no delete and no export.

The module owns no tables. It reads `Visit`, `Candidate`, `Account` and `Reminder` (modules 001, 002, 003, 006) through read-only queries in `backend/history/queries.py`, exposes five endpoints in `backend/history/api.py`, and uses separate Ninja schemas for TA and interviewer responses so email and phone cannot reach an interviewer. The PATCH schema accepts only the four editable fields and forbids any other key. The frontend adds a `history` feature with filters kept in the URL, a server-paged TanStack Table and a React Hook Form + Zod edit dialog. See [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (backend); TypeScript with React 18 (frontend)

**Primary Dependencies**: Django 5.x, Django Ninja; Vite, Tailwind CSS + shadcn/ui, TanStack Query, TanStack Table, React Router, React Hook Form + Zod

**Storage**: PostgreSQL 16. No new tables or migrations in this module; it relies on the `Visit` indexes created by module 001 (see [data-model.md](./data-model.md)).

**Testing**: pytest + pytest-django, only for the high-risk rules of this module: candidate email and phone never sent to interviewers, and non-editable fields rejected on PATCH.

**Target Platform**: Linux server (Django serves the built frontend); current desktop browsers

**Project Type**: Web application (Django JSON API + React single-page app)

**Performance Goals**: Filtered history results in under 3 seconds with several years of records (SC-002); a specific past visit found in under 30 seconds (SC-001).

**Constraints**: Records are never deleted (FR-004); no export of any kind (FR-007); interviewer responses never contain candidate email or phone (FR-012); date filters match the check-in date in the office time zone (`TIME_ZONE`), while times are stored in UTC.

**Scale/Scope**: A few hundred visits a month, tens of thousands of visit rows over several years; 5 endpoints; 4 pages and 1 edit dialog.

## Constitution Check

No constitution has been ratified: `.specify/memory/constitution.md` is still the unfilled template, so no gates apply. Running `/speckit-constitution` is suggested before implementation so later plans can be checked against agreed principles.

## Project Structure

### Documentation (this feature)

```text
specs/005-visit-history/
├── spec.md
├── plan.md              # This file
├── research.md          # Technology decisions
├── data-model.md        # Read models, edit rules, filters, indexes relied on
├── quickstart.md        # Validation scenarios
├── contracts/
│   └── api.md           # Endpoints of this module
└── tasks.md             # Task list
```

### Source Code (repository root)

```text
backend/
├── portal/
│   ├── settings.py                  # add "history" to INSTALLED_APPS (file owned by 006)
│   └── api.py                       # mount history router (file owned by 006)
├── visits/models.py                 # Visit, Candidate (read; owned by 001/002/003)
├── interview_timer/models.py        # Reminder (read; owned by 002)
├── accounts/models.py               # Account (read; owned by 006)
└── history/
    ├── __init__.py
    ├── apps.py
    ├── queries.py                   # filtered querysets, office-date range, paging
    ├── schemas.py                   # TA row, interviewer row, page wrapper, PATCH input
    ├── api.py                       # Ninja router: 5 endpoints
    ├── management/commands/seed_history.py   # synthetic multi-year data for the 3-second check
    └── tests/
        ├── test_interviewer_privacy.py
        └── test_edit_rules.py

frontend/src/
├── router.tsx                       # add history routes (file owned by 006)
├── components/layout/AppShell.tsx   # add nav entries by role (file owned by 006)
├── lib/time.ts                      # office-time formatting (owned by 006, used here)
└── features/history/
    ├── api.ts                       # response types, TanStack Query hooks, edit mutation
    ├── components/
    │   ├── HistoryFilters.tsx       # filters bound to URL search params
    │   ├── VisitTable.tsx           # TanStack Table, server paging
    │   ├── VisitDetailDialog.tsx    # every recorded field of one visit
    │   └── EditVisitDialog.tsx      # four editable fields only
    └── pages/
        ├── VisitHistoryPage.tsx
        ├── CandidateHistoryPage.tsx
        ├── InterviewerHistoryPage.tsx
        └── MyPastVisitsPage.tsx
```

**Structure Decision**: Web application layout from the shared design brief. All new backend code sits in the `backend/history/` Django app and all new frontend code in `frontend/src/features/history/`. Shared files owned by module 006 (`backend/portal/settings.py`, `backend/portal/api.py`, `frontend/src/router.tsx`, `frontend/src/components/layout/AppShell.tsx`) get only small additions. The history router declares its paths in full (for example `/visits/history`, `/interviewers/{id}/visits`) because they sit next to routes owned by modules 001 and 006.
