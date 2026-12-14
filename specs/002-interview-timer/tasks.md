---
description: "Task list for Interview Timer & Extensions"
---

# Tasks: Interview Timer & Extensions

**Input**: Design documents from `specs/002-interview-timer/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Written only for the high-risk logic in this module (timer start, extension, automatic checkout). Each test task comes before the implementation it covers and must fail first.

**Organization**: Tasks are grouped by user story. All three stories are P1; they are ordered by data flow (start, then extension, then automatic checkout).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story the task belongs to (US1, US2, US3)

---

## Phase 1: Setup

**Purpose**: Create the module's app and folders. Depends on module 006 Phase 1-2 (project setup and auth: `backend/portal/`, `backend/accounts/` with `require_role`, `frontend/src/lib/api.ts`, shadcn/ui), on module 001 (the `Visit` and `Candidate` models in `backend/visits/models.py` with their first migration), and, for User Story 3 only, on module 003's `checkout_visit` in `backend/checkout/services.py`. That work is not repeated here.

- [ ] T001 Create the `interview_timer` Django app (`__init__.py`, `apps.py`, empty `migrations/__init__.py`, `management/__init__.py`, `management/commands/__init__.py`, `tests/__init__.py`) in backend/interview_timer/
- [ ] T002 Add `interview_timer` to `INSTALLED_APPS` and set `EMAIL_TIMEOUT = 10` in backend/portal/settings.py
- [ ] T003 [P] Create the feature folder with empty `api.ts` and `components/` in frontend/src/features/interview-timer/

---

## Phase 2: Foundational

**Purpose**: Timer fields on `Visit` and shared test fixtures. Blocks all user stories.

- [ ] T004 Add `limit_at` and `extensions_used` to `Visit` (do not re-add `interview_started_at`, created by module 001) with the CHECK constraints and partial index from data-model.md (`Visit.limit_at`, `Visit.extensions_used`; skip the interviewer CHECK if 001 already creates it) in backend/visits/models.py
- [ ] T005 Generate the migration for T004, numbered after module 001's last migration, in backend/visits/migrations/0002_visit_interview_timer.py
- [ ] T006 [P] Add pytest fixtures (TA account, interviewer account, waiting visit with and without an interviewer, started visit, helper to move `interview_started_at` and `limit_at` into the past) in backend/interview_timer/tests/conftest.py
- [ ] T007 [P] Define constants `INTERVIEW_LIMIT = timedelta(hours=2)`, `EXTENSION = timedelta(minutes=15)`, `MAX_EXTENSIONS = 2` in backend/interview_timer/services.py

**Checkpoint**: `python manage.py migrate` applies cleanly; user stories can start.

---

## Phase 3: User Story 1 - Start the interview timer (Priority: P1) MVP

**Goal**: A TA member starts the interview on a waiting visit with an interviewer; start time and limit (start + 2h) are recorded.

**Independent Test**: `POST /api/visits/{id}/start` on a waiting visit with an interviewer returns 200 with `limit_at = interview_started_at + 2h`; without an interviewer, or a second time, it returns 409 (quickstart.md, User Story 1).

### Tests for User Story 1

- [ ] T008 [US1] Write tests for start: success sets `interview_started_at` from database time and `limit_at` = start + 2h with `extensions_used` 0; 409 with no interviewer; 409 on second start with original start kept; 409 on checked-out visit; start succeeds when the assigned interviewer was deactivated after assignment; 404 on unknown id; 403 for interviewer role; 401 when not signed in, in backend/interview_timer/tests/test_start.py

### Implementation for User Story 1

- [ ] T009 [US1] Implement `start_interview(visit_id)` as one guarded UPDATE setting data-model.md `Visit.interview_started_at` and `Visit.limit_at`, without checking the interviewer's `is_active` (a deactivated assigned interviewer can still take the interview), re-reading the visit to return the 404/409 reason when no row changed, in backend/interview_timer/services.py
- [ ] T010 [US1] Add Ninja router with `POST /visits/{id}/start` (`django_auth`, `require_role("ta", "admin")`, response and error messages per contracts/api.md) in backend/interview_timer/api.py
- [ ] T011 [US1] Mount the interview_timer router in backend/portal/api.py
- [ ] T012 [P] [US1] Add `useStartInterview` TanStack Query mutation that posts to `/api/visits/{id}/start` and invalidates the live view query on success in frontend/src/features/interview-timer/api.ts
- [ ] T013 [US1] Add `StartInterviewButton` (disabled when the visit has no interviewer; shows the 409 `detail` in a toast) for module 004's waiting rows in frontend/src/features/interview-timer/components/StartInterviewButton.tsx

**Checkpoint**: T008 passes; User Story 1 scenarios in quickstart.md pass.

---

## Phase 4: User Story 2 - Reminder and extension when the limit is crossed (Priority: P1)

**Goal**: When an in-interview visit reaches its limit with fewer than 2 extensions, the worker extends the limit by 15 minutes and sends a reminder email; a failed email is recorded as `failed` and the extension still applies.

**Independent Test**: Set a started visit's `limit_at` in the past and run `python manage.py run_timer_worker --once`; one email is sent, `extensions_used` is 1, `limit_at` is start + 2h15m, a `Reminder` row is `sent` (quickstart.md, User Story 2).

### Tests for User Story 2

- [ ] T014 [US2] Write tests for the worker step: extension 1 (limit start + 2h15m, Reminder 1 sent, email subject/body/from/to per contracts/api.md); extension 2 (start + 2h30m, "Extension 2 of 2."); new limit is computed from the previous `limit_at`, not now; visit checked out before the limit gets no email, no extension, no Reminder; visit checked out between selection and update gets nothing (guarded update changes no rows); send failure leaves `extensions_used` incremented and Reminder `failed`; a step run more than 1 minute after the limit it crossed applies the extension, sends no email and leaves Reminder `failed`; never more than 2 extensions, in backend/interview_timer/tests/test_extension.py

### Implementation for User Story 2

- [ ] T015 [P] [US2] Create the `Reminder` model with fields and constraints from data-model.md (`Reminder.visit`, `Reminder.number`, `Reminder.attempted_at`, `Reminder.status`) in backend/interview_timer/models.py
- [ ] T016 [US2] Generate the migration for T015 in backend/interview_timer/migrations/0001_initial.py
- [ ] T017 [P] [US2] Add the reminder email text template per contracts/api.md in backend/templates/emails/reminder.txt
- [ ] T018 [US2] Implement `send_reminder(visit, number) -> bool` with `send_mail` from `DEFAULT_FROM_EMAIL` to `visit.candidate.email`, catching and logging every send exception, in backend/interview_timer/emails.py
- [ ] T019 [US2] Implement `process_next_due_visit()`: one transaction that selects one due visit `FOR UPDATE SKIP LOCKED` ordered by `limit_at`, applies the guarded extension (data-model.md `Visit.extensions_used`, `Visit.limit_at`) and inserts the `Reminder` as `failed`; after commit calls `send_reminder` only if the step ran within 1 minute of the limit it crossed, and sets `status = sent` on success; returns whether a visit was processed, in backend/interview_timer/services.py
- [ ] T020 [US2] Implement the `run_timer_worker` management command: repeat `process_next_due_visit()` until it returns false, sleep 15 s, loop forever; `--once` runs one pass; log and continue on errors in a step, in backend/interview_timer/management/commands/run_timer_worker.py

**Checkpoint**: T014 passes; User Story 2 scenarios in quickstart.md pass, including the failed-email case.

---

## Phase 5: User Story 3 - Automatic checkout after the second extension (Priority: P1)

**Goal**: A visit still in interview when its second extension runs out is checked out by "system" through module 003, with checkout time = `limit_at`.

**Independent Test**: A visit with 2 extensions and `limit_at` in the past is checked out by the next `run_timer_worker --once`: `checked_out_by_system` true, outcome `auto_checkout_after_second_extension`, total 2h30m, no third email (quickstart.md, User Story 3).

### Tests for User Story 3

- [ ] T021 [US3] Write tests: visit with 2 extensions at its limit is checked out by system with `checked_out_at = limit_at` and total time 2h30m; no third Reminder or email; catch-up from a limit 1 hour in the past runs extension 1, extension 2 and checkout in one pass with no emails sent, both Reminders `failed`, and checkout time start + 2h30m; a person's checkout recorded first wins and the worker sends nothing, in backend/interview_timer/tests/test_auto_checkout.py

### Implementation for User Story 3

- [ ] T022 [US3] Add the `extensions_used == MAX_EXTENSIONS` branch to `process_next_due_visit()` that calls `checkout_visit(visit.id, by_system=True)` from backend/checkout/services.py and treats "already checked out" as done, in backend/interview_timer/services.py
- [ ] T023 [US3] Confirm `checkout_visit(by_system=True)` in backend/checkout/services.py sets `checked_out_at` to the visit's `limit_at` as required by contracts/api.md; if it does not, raise it with module 003 rather than working around it in backend/interview_timer/services.py

**Checkpoint**: T021 passes; all quickstart.md scenarios pass.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T024 Run `pytest interview_timer/tests` from backend/ and every scenario in specs/002-interview-timer/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Needs module 006 Phase 1-2 and module 001's `Visit` model and migration (which already include `interview_started_at` and `checked_out_at`).
- **Foundational (Phase 2)**: Needs Setup. Blocks all user stories.
- **US1 (Phase 3)**: Needs Foundational.
- **US2 (Phase 4)**: Needs Foundational. Its tests use started visits from fixtures (T006), so it does not need US1's endpoint.
- **US3 (Phase 5)**: Needs US2 (T019 `process_next_due_visit`, T020 worker) and module 003's `checkout_visit`.
- **Polish (Phase 6)**: Needs all stories.

### Within Each User Story

- Test task first; it must fail before implementation.
- Model and migration before services; services before the endpoint or command.
- T009, T019 and T022 all edit backend/interview_timer/services.py, so they run in order.

### Parallel Opportunities

- T003 alongside T001-T002.
- T006 and T007 alongside T004-T005.
- In US1, T012 (frontend) alongside T009-T011 (backend).
- In US2, T015 and T017 together.
- US1 and US2 can be built by two people once Phase 2 is done.

---

## Parallel Example: User Story 2

```bash
Task: "Create the Reminder model in backend/interview_timer/models.py"
Task: "Add the reminder email text template in backend/templates/emails/reminder.txt"
```

## Parallel Example: User Story 1

```bash
Task: "Implement start_interview in backend/interview_timer/services.py"
Task: "Add useStartInterview mutation in frontend/src/features/interview-timer/api.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2.
2. Phase 3: start the interview and record the limit.
3. Validate with quickstart.md, User Story 1.

### Incremental Delivery

1. US1: interviews can be started and the live view shows time remaining.
2. US2: worker applies extensions and sends reminders.
3. US3: worker closes visits after the second extension (needs module 003).

US2 and US3 together deliver the time-limit rule; do not release US2 to production without US3, or visits would stay open past 2h30m.

---

## Notes

- `[P]` tasks touch different files and do not depend on unfinished tasks.
- The worker runs as its own long-running process (`python manage.py run_timer_worker`) next to the web process; how it is supervised in production belongs to module 006's deployment setup.
- The live view badges ("extension n of 2", "reminder not delivered") belong to module 004, which reads this module's data.
