---

description: "Task list for Visit Checkout & Outcome"
---

# Tasks: Visit Checkout & Outcome

**Input**: Design documents from `specs/003-visit-checkout/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Only for the high-risk logic named in the shared design: checkout race and outcome rules, system checkout time, and candidate email/phone never sent to interviewers. Each test task comes before the implementation it covers and must fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md (US1, US2, US2a, US3)

---

## Phase 1: Setup

**Purpose**: Create the checkout app and the UI pieces it needs.

Depends on 006 Phase 1-2 (project setup and auth: `backend/`, `frontend/`, settings, NinjaAPI, API client, routing, `require_role`), on 001 (the `Visit` and `Candidate` models in `backend/visits/models.py`, including the nullable `Visit.interview_started_at` and `Visit.checked_out_at` columns) and on 002's migration that adds `limit_at` and `extensions_used` to `Visit`. That work is not repeated here.

- [ ] T001 Create the Django app files `backend/checkout/__init__.py`, `backend/checkout/apps.py` and `backend/checkout/tests/__init__.py`, and add `"checkout"` to `INSTALLED_APPS` in `backend/portal/settings.py`
- [ ] T002 [P] Add the shadcn/ui `alert-dialog` and `sonner` components to `frontend/src/components/ui/alert-dialog.tsx` and `frontend/src/components/ui/sonner.tsx`, and mount `<Toaster />` once in `frontend/src/App.tsx` (skip any part another module has already added)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Checkout columns, constraints and the skeleton of the single checkout function. Every story and the 002 worker depend on these.

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T003 Write constraint tests in `backend/checkout/tests/test_visit_constraints.py`: saving a visit that breaks `visit_outcome_valid`, `visit_outcome_iff_checked_out`, `visit_checked_out_by_one_actor` or `visit_total_time_matches_outcome` raises `IntegrityError` (data-model.md, Constraints)
- [ ] T004 Add `Visit.Outcome` choices and the fields `Visit.checked_out_by`, `Visit.checked_out_by_system`, `Visit.outcome`, `Visit.total_interview_time` (data-model.md, Fields added by this module; `Visit.checked_out_at` already exists from 001 and is not added again), the four named check constraints and the `(outcome)` index to `backend/visits/models.py`
- [ ] T005 Generate the migration with `python manage.py makemigrations visits --name visit_checkout` into `backend/visits/migrations/NNNN_visit_checkout.py` (depends on the latest 001 and 002 migrations); check that it adds only `checked_out_by`, `checked_out_by_system`, `outcome`, `total_interview_time`, the four constraints and the index, and no `AddField` for `checked_out_at`; run it and confirm T003 passes
- [ ] T006 Create `backend/checkout/services.py` with `AlreadyCheckedOut` and `checkout_visit(visit_id, by_account=None, by_system=False)`: argument check (exactly one actor, else `ValueError`), `transaction.atomic()`, `select_for_update()` read, `AlreadyCheckedOut` for a closed visit, guarded `UPDATE ... WHERE checked_out_at IS NULL` with row-count check, return the reloaded visit (contracts/api.md, Internal contract). Outcome branches are added per story.
- [ ] T007 Create the Ninja router and the `CheckoutResult` schema (no candidate email or phone; contracts/api.md) in `backend/checkout/api.py`, and mount the router in `backend/portal/api.py`
- [ ] T008 [P] Create `frontend/src/features/checkout/api.ts` with the `CheckoutResult` type and a shared `onSuccess` that invalidates the live view query key exported by `frontend/src/features/live-view/api.ts` (module 004) and an `onError` that shows the 409 `detail` in a Sonner toast

**Checkpoint**: Migration applied, constraints enforced, `checkout_visit` callable and refusing closed visits.

---

## Phase 3: User Story 1 - TA checks out a finished candidate (Priority: P1) MVP

**Goal**: A TA member or admin closes an in-interview visit; the portal records checkout time, who checked out, outcome and total interview time.

**Independent Test**: Quickstart scenario 1: check out an in-interview visit before 2 hours; it closes with `finished_within_limit`, the TA member, checkout time and total time; a second checkout gets 409.

### Tests for User Story 1

> Write these first and make sure they fail before T011.

- [ ] T009 [P] [US1] Outcome rule tests in `backend/checkout/tests/test_outcome_rules.py`: account checkout of an in-interview visit gives `finished_within_limit` at start + 1h and exactly at start + 2h, and `finished_during_extension` at start + 2h + 1s while `extensions_used` is still 0 (worker not yet run) and at start + 2h10m with `extensions_used = 1` (freeze time, e.g. by passing a fixed `now` via `django.utils.timezone.now` patch); `checked_out_by`, `checked_out_at` and `total_interview_time = checked_out_at - interview_started_at` are recorded (data-model.md, Outcome decision rules 5-6); both or neither actor raises `ValueError`
- [ ] T010 [P] [US1] Race tests in `backend/checkout/tests/test_checkout_race.py`: a second `checkout_visit` on a closed visit raises `AlreadyCheckedOut` and changes nothing; two concurrent calls on one visit from separate threads (`transaction=True` test) leave exactly one checkout recorded and one `AlreadyCheckedOut`

### Implementation for User Story 1

- [ ] T011 [US1] Add the in-interview account branch to `checkout_visit` in `backend/checkout/services.py`: outcome from elapsed time (`checked_out_at <= Visit.interview_started_at + 2h` gives `finished_within_limit`, else `finished_during_extension`; do not read `Visit.extensions_used`), `checked_out_at = now`, `total_interview_time` from `Visit.interview_started_at` (data-model.md, rules 5-6)
- [ ] T012 [US1] Add `POST /visits/{id}/checkout` to `backend/checkout/api.py`: `require_role("ta", "admin")`, 404 for an unknown visit, call `checkout_visit(id, by_account=request.user)`, map `AlreadyCheckedOut` to 409 `"This visit is already checked out."`, return `CheckoutResult` (contracts/api.md)
- [ ] T013 [P] [US1] Add the `useCheckoutVisit` TanStack Query mutation calling `POST /api/visits/{id}/checkout` to `frontend/src/features/checkout/api.ts`
- [ ] T014 [US1] Create `frontend/src/features/checkout/components/CheckoutButton.tsx`: a button that opens a shadcn/ui `AlertDialog` ("Check out <candidate name>?"), runs `useCheckoutVisit` on confirm, disables itself while pending
- [ ] T015 [US1] Render `CheckoutButton` on each in-interview row for TA members and admins in the live view row components under `frontend/src/features/live-view/components/` (module 004)

**Checkpoint**: Quickstart scenario 1 passes.

---

## Phase 4: User Story 2 - System checks out after the second extension (Priority: P1)

**Goal**: The 002 worker closes a visit whose second extension ran out, with "system" as who checked out and the limit time as checkout time.

**Independent Test**: Quickstart scenario 2: the visit closes with `checked_out_by_system = true`, `auto_checkout_after_second_extension`, `checked_out_at = limit_at` and total time 2h30m.

### Tests for User Story 2

> Write these first and make sure they fail before T017.

- [ ] T016 [P] [US2] System checkout tests in `backend/checkout/tests/test_system_checkout.py`: `checkout_visit(id, by_system=True)` on an in-interview visit with `extensions_used = 2` and `limit_at` in the past sets `Visit.checked_out_by_system = True`, `Visit.checked_out_by = None`, `Visit.outcome = auto_checkout_after_second_extension`, `Visit.checked_out_at = limit_at` even when called minutes late, and `Visit.total_interview_time` = 2h30m; it raises `ValueError` for a waiting visit, for `extensions_used < 2` and for `limit_at` in the future; a concurrent TA checkout and system checkout leave exactly one checkout recorded

### Implementation for User Story 2

- [ ] T017 [US2] Add the system branch to `checkout_visit` in `backend/checkout/services.py`: eligibility check, `checked_out_at = Visit.limit_at`, outcome `auto_checkout_after_second_extension` (data-model.md, rules 2-3)
- [ ] T018 [US2] Document the worker-facing contract in the `checkout_visit` docstring in `backend/checkout/services.py` (call inside the worker transaction, catch `AlreadyCheckedOut` and skip) so module 002's `backend/interview_timer/management/commands/run_timer_worker.py` can call it as described in contracts/api.md

**Checkpoint**: Quickstart scenario 2 passes with the 002 worker running.

---

## Phase 5: User Story 2a - Interviewer marks their interview finished (Priority: P1)

**Goal**: The visit's interviewer checks the candidate out by marking their own in-interview visit finished.

**Independent Test**: Quickstart scenario 3: interviewer A finishes their own visit (200, checked out by A); interviewer B, a TA member, a waiting visit and a closed visit are refused.

### Tests for User Story 2a

> Write these first and make sure they fail before T020.

- [ ] T019 [P] [US2a] Endpoint tests in `backend/checkout/tests/test_finish_endpoint.py` with the Django test client: own in-interview visit returns 200 with `checked_out_by` = the interviewer and the outcome by elapsed time; another interviewer's visit returns 403; own waiting visit returns 403; own closed visit returns 409 and the visit is unchanged; TA member or admin returns 403; unknown id returns 404; the 200 body contains neither the candidate's email nor phone (no key and no value match)

### Implementation for User Story 2a

- [ ] T020 [US2a] Add `POST /visits/{id}/finish` to `backend/checkout/api.py`: interviewer role only, 404 for an unknown visit, 403 if `Visit.interviewer` is not `request.user`, 409 if closed, 403 if waiting, then `checkout_visit(id, by_account=request.user)` and return `CheckoutResult` (contracts/api.md, check order)
- [ ] T021 [P] [US2a] Add the `useFinishVisit` mutation calling `POST /api/visits/{id}/finish` to `frontend/src/features/checkout/api.ts`
- [ ] T022 [US2a] Extend `frontend/src/features/checkout/components/CheckoutButton.tsx` with a `mode: "checkout" | "finish"` prop: "Mark finished" label, dialog text and `useFinishVisit` for interviewers
- [ ] T023 [US2a] Render `CheckoutButton` with `mode="finish"` on the interviewer's in-interview rows only (not waiting rows) in the live view row components under `frontend/src/features/live-view/components/` (module 004)

**Checkpoint**: Quickstart scenario 3 passes.

---

## Phase 6: User Story 3 - TA checks out a candidate who left before the interview (Priority: P2)

**Goal**: A TA member closes a waiting visit so the candidate no longer shows as on site.

**Independent Test**: Quickstart scenario 4: checking out a waiting visit gives `left_before_interview`, empty interview start and total time, and the candidate can check in again.

### Tests for User Story 3

> Write this first and make sure it fails before T025.

- [ ] T024 [P] [US3] Tests in `backend/checkout/tests/test_left_before_interview.py`: account checkout of a waiting visit sets `Visit.outcome = left_before_interview`, keeps `Visit.interview_started_at` and `Visit.total_interview_time` null, records `Visit.checked_out_by` and `Visit.checked_out_at` (data-model.md, rule 4); a second checkout raises `AlreadyCheckedOut`

### Implementation for User Story 3

- [ ] T025 [US3] Add the waiting branch to `checkout_visit` in `backend/checkout/services.py` (data-model.md, rule 4)
- [ ] T026 [US3] Render `CheckoutButton` on each waiting row for TA members and admins, with dialog text "Check out <candidate name>? They will be recorded as having left before the interview.", in the live view row components under `frontend/src/features/live-view/components/` (module 004)

**Checkpoint**: All four stories pass their quickstart scenarios.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T027 Run `pytest checkout` from `backend/` and every scenario in `specs/003-visit-checkout/quickstart.md`; time scenario 1 step 5 against SC-001 (under 15 seconds)
- [ ] T028 [P] Confirm that module 005's edit schema in `backend/history/schemas.py` does not accept `Visit.checked_out_at` or any field from data-model.md "Fields added by this module", so checkout data stays read-only after closing

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: After 006 Phase 1-2, 001 (`Visit` model) and 002's timer-field migration.
- **Foundational (Phase 2)**: After Setup. Blocks all user stories.
- **User stories (Phases 3-6)**: After Foundational. Each adds its own branch to `checkout_visit`, so backend tasks touching `backend/checkout/services.py` run one at a time.
- **Polish (Phase 7)**: After the stories being delivered.

### User Story Dependencies

- **US1 (P1)**: After Foundational. Creates `CheckoutButton` and the TA endpoint.
- **US2 (P1)**: After Foundational. Backend only; independent of US1. End-to-end validation also needs 002's worker.
- **US2a (P1)**: After Foundational for the backend. Its service branch is the US1 in-interview branch (T011), so T020 depends on T011. T022 extends the component from T014.
- **US3 (P2)**: After Foundational for the backend. T026 needs `CheckoutButton` from T014.

### Within Each User Story

- Test tasks first; they must fail before the implementation task.
- Service branch, then endpoint, then frontend mutation, then component, then live view integration.

### Parallel Opportunities

- T002 runs alongside T001; T008 alongside T003-T007.
- Test tasks T009, T010, T016, T019 and T024 are in separate files and can be written together once Foundational is done.
- Frontend mutations (T013, T021) can be written while the backend branches are in progress.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Outcome rule tests in backend/checkout/tests/test_outcome_rules.py"
Task: "Race tests in backend/checkout/tests/test_checkout_race.py"

# Frontend mutation alongside the backend branch and endpoint:
Task: "Add useCheckoutVisit to frontend/src/features/checkout/api.ts"
Task: "Add the in-interview branch to checkout_visit in backend/checkout/services.py"
```

## Parallel Example: Tests for all stories

```bash
Task: "System checkout tests in backend/checkout/tests/test_system_checkout.py"
Task: "Endpoint tests in backend/checkout/tests/test_finish_endpoint.py"
Task: "Tests in backend/checkout/tests/test_left_before_interview.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational.
3. Phase 3: US1.
4. Stop and validate with quickstart scenario 1.

### Incremental Delivery

1. Setup + Foundational: schema and checkout function ready.
2. US1: TA checkout of in-interview visits (MVP).
3. US2: system checkout; unblocks module 002's automatic checkout.
4. US2a: interviewer "Mark finished".
5. US3: checkout of candidates who left before the interview.

### Parallel Team Strategy

1. Team completes Setup + Foundational together.
2. Developer A: backend branches and endpoints in order US1, US2, US2a, US3 (one file, `backend/checkout/services.py`).
3. Developer B: frontend mutations, `CheckoutButton` and live view integration.

---

## Notes

- `checkout_visit` is the only code that writes the checkout fields; module 002 must not write them directly.
- Module 004 owns the live view row components; coordinate the row props (visit id, candidate name, status) with that module.
- The migration number `NNNN` is whatever follows the last 001/002 migration in `backend/visits/migrations/`.
