---
description: "Task list for module 001 Visit Check-in"
---

# Tasks: Visit Check-in

**Input**: Design documents from `specs/001-visit-check-in/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: Only for the high-risk rule owned by this module: open-visit uniqueness, including concurrent check-ins. Test tasks come before the implementation they cover and must fail first.

**Organization**: Tasks are grouped by user story so each story can be built and checked on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on unfinished tasks)
- **[Story]**: User story the task belongs to (US1, US2, US3)

## Path Conventions

Web application: `backend/` (Django apps) and `frontend/src/` (React features), as in [plan.md](./plan.md).

---

## Phase 1: Setup

**Purpose**: Module scaffolding only. Depends on 006 Phase 1-2 (project setup and auth): Django project, PostgreSQL connection, `Account` model, NinjaAPI with session auth and role check, CSRF, frontend shell, `src/lib/api.ts`, router and role guards. That work is not repeated here.

- [ ] T001 Create the `visits` Django app (`backend/visits/__init__.py`, `backend/visits/apps.py`, `backend/visits/migrations/__init__.py`, `backend/visits/tests/__init__.py`) and add `"visits"` to `INSTALLED_APPS` in `backend/portal/settings.py`
- [ ] T002 [P] Add the shadcn/ui components this module uses that 006 has not added yet (form, input, table, dialog, switch, popover, command) with `npx shadcn@latest add` into `frontend/src/components/ui/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, constraints and the router that every story in this module uses.

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T003 Define `Candidate` (lowercase-unique email, CHECK `email = LOWER(email)`) in `backend/visits/models.py`
- [ ] T004 Define `Visit` with the 001 fields plus nullable `interview_started_at` and `checked_out_at`, all FKs `PROTECT`, the `visit_one_open_per_candidate` partial unique constraint, the `visit_started_needs_interviewer` CHECK and the four 001 indexes from `data-model.md`, plus a `status` property derived from the two timestamps, in `backend/visits/models.py`
- [ ] T005 Generate `backend/visits/migrations/0001_initial.py` with `python manage.py makemigrations visits` and confirm with `python manage.py sqlmigrate visits 0001` that the partial unique index and CHECK constraints appear in the SQL
- [ ] T006 [P] Add `InterviewerRef` and `Interviewer` (id, name, email, is_active, has_password) response schemas in `backend/visits/schemas.py`
- [ ] T007 Create the Ninja router in `backend/visits/api.py` with `django_auth` and the 006 role check for `ta`/`admin`, add `GET /api/interviewers?active=` (ordered by name, `role = interviewer` only), and mount the router in `backend/portal/api.py`
- [ ] T008 [P] Add the `useInterviewers(active?)` TanStack Query hook in `frontend/src/features/checkin/api.ts`

**Checkpoint**: Migration applied, `GET /api/interviewers` answers for TA/admin and returns 403 for interviewers.

---

## Phase 3: User Story 1 - Check in an arriving candidate (Priority: P1) MVP

**Goal**: A TA member checks a candidate in. The visit is created in "waiting" with check-in time and TA member, a returning candidate is pre-filled, and a candidate already on site is refused.

**Independent Test**: Quickstart Scenario 1. Check in with all fields: 201, status `waiting`. Missing or invalid fields: 400 per field. Same email again: 409. Known email: pre-fill returns the last name and phone.

### Tests for User Story 1

> Write these tests first and make sure they fail before T011.

- [ ] T009 [US1] Test in `backend/visits/tests/test_open_visit_uniqueness.py`: a check-in for an email that already has an open visit (any letter case) returns 409 and leaves exactly one open visit; after `checked_out_at` is set on that visit, a new check-in returns 201 and links the second visit to the same `Candidate`
- [ ] T010 [US1] Test in `backend/visits/tests/test_open_visit_uniqueness.py` (`@pytest.mark.django_db(transaction=True)`): two threads check in the same email at the same moment; exactly one gets 201, the other gets 409, and only one open visit exists

### Implementation for User Story 1

- [ ] T011 [P] [US1] Add `CheckInIn` (email validated and lowercased; name, phone, role trimmed and non-blank with max lengths; optional `interviewer_id`), `Visit` response and `LastVisitOut` schemas in `backend/visits/schemas.py`
- [ ] T012 [US1] Implement `check_in(by_account, email, name, phone, role, interviewer_id=None)` in `backend/visits/services.py`: one `transaction.atomic()`, `Candidate.objects.get_or_create` on the lowercase email, check the optional interviewer is an active `role = interviewer` account, create the `Visit` with server time inside a savepoint, and turn an `IntegrityError` on `visit_one_open_per_candidate` into an `AlreadyOnSite` error
- [ ] T013 [US1] Add `POST /api/visits` (201; 400 for an invalid interviewer; 409 "This candidate is already on site.") in `backend/visits/api.py`
- [ ] T014 [US1] Add `GET /api/candidates/{email}/last-visit` (latest visit by `checked_in_at`; 404 for an unknown email) in `backend/visits/api.py`
- [ ] T015 [P] [US1] Add `useLastVisit(email)` (enabled only for a valid email, 404 treated as "no pre-fill") and `useCheckIn()` hooks in `frontend/src/features/checkin/api.ts`
- [ ] T016 [P] [US1] Build `CheckInForm` with React Hook Form + Zod (required email, name, phone, role; email format) in `frontend/src/features/checkin/components/CheckInForm.tsx`. On email blur, fill name and phone from `useLastVisit` and keep them editable. Map server 400 errors to fields and show the 409 message under the email field
- [ ] T017 [US1] Build `CheckInPage` (form plus a summary of the visit just created) in `frontend/src/features/checkin/pages/CheckInPage.tsx`
- [ ] T018 [US1] Add the `/check-in` route for `ta`/`admin` in `frontend/src/router.tsx` and its nav entry in `frontend/src/components/layout/AppShell.tsx`

**Checkpoint**: T009 and T010 pass. Quickstart Scenario 1 passes via curl and in the browser.

---

## Phase 4: User Story 2 - Record the interviewer (Priority: P1)

**Goal**: A TA member records exactly one active interviewer on a waiting visit and can replace them until the interview starts.

**Independent Test**: Quickstart Scenario 3. With an interviewer account present (added by US3, or created in `python manage.py shell` if US3 is not built yet), pick an interviewer on a waiting visit, then pick another: the visit holds only the second. After `interview_started_at` is set, the change returns 409.

### Implementation for User Story 2

- [ ] T019 [P] [US2] Add the `AssignInterviewerIn` schema (`interviewer_id` required) in `backend/visits/schemas.py`
- [ ] T020 [US2] Implement `assign_interviewer(visit_id, interviewer_id)` in `backend/visits/services.py`: reject an interviewer that is not an active `role = interviewer` account; run `Visit.objects.filter(id=visit_id, interview_started_at__isnull=True, checked_out_at__isnull=True).update(interviewer_id=...)`; if 0 rows changed, raise not-found when the visit does not exist and `InterviewerLocked` otherwise
- [ ] T021 [US2] Add `PATCH /api/visits/{id}/interviewer` (200 `Visit`; 400 invalid interviewer; 404; 409 "The interviewer cannot be changed after the interview has started.") in `backend/visits/api.py`
- [ ] T022 [P] [US2] Add the `useAssignInterviewer(visitId)` hook in `frontend/src/features/checkin/api.ts`. It invalidates visit and live-view queries on success
- [ ] T023 [P] [US2] Build `InterviewerPicker` as a shadcn/ui Combobox (Popover + Command) over `useInterviewers(true)` in `frontend/src/features/checkin/components/InterviewerPicker.tsx`
- [ ] T024 [US2] Build `AssignInterviewer` (current interviewer, picker to record or replace, 409 message shown and picker disabled once started) in `frontend/src/features/checkin/components/AssignInterviewer.tsx`. Export it for the module 004 waiting list
- [ ] T025 [US2] Add the optional `InterviewerPicker` field to `frontend/src/features/checkin/components/CheckInForm.tsx` and show `AssignInterviewer` in the visit summary in `frontend/src/features/checkin/pages/CheckInPage.tsx`

**Checkpoint**: Quickstart Scenario 3 passes. With module 002 present, a start without an interviewer returns 409.

---

## Phase 5: User Story 3 - Maintain the interviewer list (Priority: P1)

**Goal**: TA members add, edit, deactivate and reactivate interviewers. Each interviewer has a login account and gets an invite. Nobody can be deleted.

**Independent Test**: Quickstart Scenario 2. Add an interviewer: 201, invite in the console, pickable. Duplicate email of any account: 409. Deactivate: not in `?active=true`, and their session gets 401. Reactivate: pickable again. No delete.

### Implementation for User Story 3

- [ ] T026 [P] [US3] Add `InterviewerCreateIn` (name required and trimmed; email validated and lowercased) and `InterviewerUpdateIn` (optional name and email, at least one) schemas in `backend/visits/schemas.py`
- [ ] T027 [US3] Implement `add_interviewer(name, email)` in `backend/visits/services.py`: in `transaction.atomic()`, create the `Account` with `role = interviewer`, `is_active = True` and an unusable password; turn an `IntegrityError` on the email into `EmailInUse`; send the invite with 006's `send_invite(account)` from `backend/accounts/services.py` in `transaction.on_commit`
- [ ] T028 [US3] Implement `update_interviewer(id, name=None, email=None)` and `set_interviewer_active(id, active)` in `backend/visits/services.py`: match only `role = interviewer` (otherwise not found); lowercase the email; `IntegrityError` becomes `EmailInUse`; when the email changes on an account without a usable password, send a new invite in `transaction.on_commit`
- [ ] T029 [US3] Add `POST /api/interviewers`, `PATCH /api/interviewers/{id}`, `POST /api/interviewers/{id}/deactivate` and `POST /api/interviewers/{id}/reactivate` with the status codes from `contracts/api.md` in `backend/visits/api.py`. Do not add a delete route
- [ ] T030 [P] [US3] Add `useAddInterviewer`, `useUpdateInterviewer`, `useSetInterviewerActive` and `useResendInvite` (calls the 006 endpoint `POST /api/accounts/{id}/resend-invite`) hooks in `frontend/src/features/checkin/api.ts`
- [ ] T031 [P] [US3] Build `InterviewerDialog` (add and edit; React Hook Form + Zod; 409 shown under email) in `frontend/src/features/checkin/components/InterviewerDialog.tsx`
- [ ] T032 [P] [US3] Build `InterviewerTable` with TanStack Table (name, email, status, active switch, edit, "resend invite" when `has_password` is false, no delete) in `frontend/src/features/checkin/components/InterviewerTable.tsx`
- [ ] T033 [US3] Build `InterviewersPage` (active/deactivated/all filter, add button, table) in `frontend/src/features/checkin/pages/InterviewersPage.tsx`
- [ ] T034 [US3] Add the `/interviewers` route for `ta`/`admin` in `frontend/src/router.tsx` and its nav entry in `frontend/src/components/layout/AppShell.tsx`

**Checkpoint**: Quickstart Scenario 2 passes, including the login effect with module 006.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T035 Confirm every endpoint in `backend/visits/api.py` returns 403 for the interviewer role and that no route deletes a visit, candidate or interviewer (quickstart "Role check")
- [ ] T036 Run all scenarios in `specs/001-visit-check-in/quickstart.md` and `pytest backend/visits/tests/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Depends on 006 Phase 1-2.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3-5)**: All depend on Foundational. All are P1, and the phase order follows spec.md.
- **Polish (Phase 6)**: Depends on all three stories.

### User Story Dependencies

- **US1**: Depends only on Foundational.
- **US2**: Needs a waiting visit (US1 `POST /api/visits`, or a row created in the shell) and an interviewer account (US3, or one created in the shell). T025 edits files from US1 (T016, T017).
- **US3**: Depends only on Foundational. In practice, build it before US2 so interviewers exist to pick.

### Within Each User Story

- Tests T009 and T010 fail before T011-T013.
- Schemas, then services, then endpoints, then frontend hooks, then components, then pages and routes.
- `backend/visits/schemas.py`, `services.py` and `api.py` are shared across stories. Tasks in the same file are not marked [P] against each other.

### Cross-module

- 002 adds `limit_at` and `extensions_used` and 003 adds the checkout fields to `backend/visits/models.py` through new migrations after `0001_initial.py`.
- 004 imports `AssignInterviewer` from `frontend/src/features/checkin/components/AssignInterviewer.tsx`.

## Parallel Examples

### Foundational

```text
Task: "T006 Add InterviewerRef and Interviewer schemas in backend/visits/schemas.py"
Task: "T008 Add useInterviewers hook in frontend/src/features/checkin/api.ts"
```

### User Story 1 (after T009 and T010 are written)

```text
Task: "T011 Add CheckInIn, Visit and LastVisitOut schemas in backend/visits/schemas.py"
Task: "T015 Add useLastVisit and useCheckIn hooks in frontend/src/features/checkin/api.ts"
Task: "T016 Build CheckInForm in frontend/src/features/checkin/components/CheckInForm.tsx"
```

### User Story 3

```text
Task: "T030 Add interviewer mutation hooks in frontend/src/features/checkin/api.ts"
Task: "T031 Build InterviewerDialog in frontend/src/features/checkin/components/InterviewerDialog.tsx"
Task: "T032 Build InterviewerTable in frontend/src/features/checkin/components/InterviewerTable.tsx"
```

Backend (T026-T029) and frontend (T030-T034) work for US3 can run side by side once the contract is agreed.

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2.
2. Phase 3 (US1): tests first, then implementation.
3. Stop and validate with quickstart Scenario 1 and the pytest file. Candidates can now be checked in.

### Incremental Delivery

1. Setup + Foundational: tables and constraints in place.
2. US1: check-in works (MVP).
3. US3: interviewer list and accounts exist.
4. US2: interviewers can be recorded on waiting visits. Module 002 can start building on this.
5. Polish: role check and full quickstart run.

### Parallel Team Strategy

After Phase 2, one developer takes US1 and another takes US3. US2 follows when either finishes, because it touches US1's form and page.

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks.
- Do not mark tasks done in this file until the work is merged.
- Interviewer responses in other modules must never carry candidate email or phone. The endpoints here are TA/admin only, so that rule does not apply to them.
