# Implementation Plan: Visit Checkout & Outcome

**Branch**: `003-visit-checkout` | **Spec**: [spec.md](./spec.md)

## Summary

Close a visit exactly once and record how it ended. A TA member or admin checks out a waiting or in-interview candidate, the visit's interviewer marks their own in-interview visit finished, and the module 002 worker checks out a visit whose second extension has run out. All three paths call one function, `checkout_visit(visit_id, by_account=None, by_system=False)` in `backend/checkout/services.py`. It locks the visit row, works out the outcome and total interview time from the visit's state, and writes them with a guarded `UPDATE ... WHERE checked_out_at IS NULL`, so the first checkout wins and any later one is refused (409) or skipped (worker). PostgreSQL `CHECK` constraints keep closed visits consistent. On the frontend, a checkout button with a confirm dialog sits on each live view row; it calls the TA or interviewer endpoint and refreshes the live view on success.

## Technical Context

**Language/Version**: Python 3.12 (backend), TypeScript with React 18 (frontend)

**Primary Dependencies**: Django 5.x, Django Ninja; Vite, Tailwind CSS + shadcn/ui (`AlertDialog`, `Sonner`), TanStack Query

**Storage**: PostgreSQL 16; new columns on the existing `Visit` table (`backend/visits/models.py`), added by a migration in `backend/visits/migrations/`

**Testing**: pytest + pytest-django, only for the high-risk logic of this module: outcome rules, checkout race (close once only), system checkout time, and interviewer responses without candidate email or phone

**Target Platform**: Linux server running Django and the `run_timer_worker` process; current desktop browsers

**Project Type**: Web application (Django JSON API under `/api` + React single-page app, same origin)

**Performance Goals**: A TA member checks a candidate out in under 15 seconds (SC-001): two clicks, one request

**Constraints**: A visit closes once only, including when a TA checkout, an interviewer finish and an automatic checkout arrive together; the outcome is never chosen by a person; automatic checkout uses `limit_at` as checkout time even when the worker runs late; interviewer responses never contain candidate email or phone

**Scale/Scope**: One office; tens of open visits at a time; 2 endpoints, 1 service function, 4 new `Visit` columns, 1 frontend button component

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

No constitution has been ratified: `.specify/memory/constitution.md` is still the unfilled template, so no gates apply. Run `/speckit-constitution` to define project principles, then re-check this plan against them.

## Project Structure

### Documentation (this feature)

```text
specs/003-visit-checkout/
├── plan.md              # This file
├── research.md          # Technology decisions
├── data-model.md        # Visit checkout fields, outcome rules, state transitions
├── quickstart.md        # Validation scenarios
├── contracts/
│   └── api.md           # HTTP endpoints and the checkout_visit internal contract
└── tasks.md             # Task list
```

### Source Code (repository root)

```text
backend/
├── portal/
│   ├── settings.py              # add "checkout" to INSTALLED_APPS
│   └── api.py                   # mount the checkout router
├── visits/
│   ├── models.py                # Visit: checkout fields, Outcome choices, constraints, index (owned by 001)
│   └── migrations/
│       └── NNNN_visit_checkout.py   # adds this module's fields and constraints
└── checkout/
    ├── __init__.py
    ├── apps.py
    ├── services.py              # checkout_visit(), AlreadyCheckedOut
    ├── api.py                   # Ninja router: POST /visits/{id}/checkout, POST /visits/{id}/finish; CheckoutResult schema
    └── tests/
        ├── __init__.py
        ├── test_visit_constraints.py
        ├── test_outcome_rules.py
        ├── test_checkout_race.py
        ├── test_system_checkout.py
        ├── test_left_before_interview.py
        └── test_finish_endpoint.py

frontend/
└── src/
    ├── App.tsx                  # mount the Sonner <Toaster />
    ├── components/ui/
    │   ├── alert-dialog.tsx     # shadcn/ui
    │   └── sonner.tsx           # shadcn/ui
    └── features/
        ├── checkout/
        │   ├── api.ts           # useCheckoutVisit, useFinishVisit (TanStack Query mutations)
        │   └── components/
        │       └── CheckoutButton.tsx
        └── live-view/
            └── components/      # owned by 004; rows render CheckoutButton
```

**Structure Decision**: Web application layout from the shared design. Checkout logic lives in its own Django app, `backend/checkout/`, so the TA endpoint, the interviewer endpoint and the 002 worker import one function. The checkout columns stay on the `Visit` model in `backend/visits/models.py` (one model, one file), added through a migration in `backend/visits/migrations/`. The frontend adds `frontend/src/features/checkout/` with the mutations and one button component; module 004's live view rows render that button, so this module has no page of its own.
