---

description: "Task list for module 004 Live View"
---

# Tasks: Live View

**Input**: Design documents from `specs/004-live-view/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: Only for the high-risk rules of this module: candidate email and phone are never sent to interviewers (US3), and live view polling does not count as user activity (US1). Each test task comes before the implementation it covers and must fail first.

**Organization**: Tasks are grouped by user story so each story can be built and checked on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: User story the task belongs to (US1, US2, US3)

## Path Conventions

Web application: `backend/` (Django project) and `frontend/src/` (React app), as in [plan.md](./plan.md).

---

## Phase 1: Setup

**Purpose**: Confirm what this module builds on and create its packages.

This module depends on, and does not repeat:

- **006 Phase 1-2** (project setup and auth): `backend/`, `frontend/`, settings, NinjaAPI in `backend/portal/api.py`, session middleware with `X-Background-Poll` handling, role guards, `frontend/src/lib/api.ts`, `frontend/src/lib/queryClient.ts`, `frontend/src/lib/time.ts`, `frontend/src/router.tsx`, `frontend/src/components/layout/AppShell.tsx`.
- **001**: `Candidate` and `Visit` models with their indexes in `backend/visits/models.py`; `PATCH /api/visits/{id}/interviewer` and its hook in `frontend/src/features/checkin/api.ts`.
- **002**: `Visit` timer fields, `Reminder` model in `backend/interview_timer/models.py`, `POST /api/visits/{id}/start` and its hook in `frontend/src/features/interview-timer/api.ts`, and the `run_timer_worker` command.
- **003** (for the checkout action in US1 and "Mark finished" in US3 only): `POST /api/visits/{id}/checkout`, `POST /api/visits/{id}/finish` and their hooks in `frontend/src/features/checkout/api.ts`.

- [ ] T001 Create the backend package files `backend/live_view/__init__.py` and `backend/live_view/tests/__init__.py`
- [ ] T002 [P] Create the frontend feature folders `frontend/src/features/live-view/pages/` and `frontend/src/features/live-view/components/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The open-visit query and the mounted endpoint that every story uses.

- [ ] T003 Implement `open_visits()` in `backend/live_view/queries.py`: one query for visits with `checked_out_at IS NULL`, `select_related("candidate", "interviewer", "checked_in_by")`, split in Python into `waiting` (ordered by `checked_in_at`) and `in_interview` (ordered by `limit_at`), per data-model.md Selection rules
- [ ] T004 Create the Ninja `Router(auth=django_auth)` with an empty `GET /live-view` handler in `backend/live_view/api.py` and mount it under `/api` in `backend/portal/api.py`

**Checkpoint**: `GET /api/live-view` is reachable for a signed-in user and returns 401 when signed out.

---

## Phase 3: User Story 1 - See who is on site right now (Priority: P1) MVP

**Goal**: TA members and admins see every open visit in "Waiting" or "In interview", updated without reloading, and can act on each visit.

**Independent Test**: Check in two candidates and start one interview; the live view shows one under "Waiting" and one under "In interview" within 5 seconds. Check one out; it disappears. (quickstart.md Scenario 1)

### Tests for User Story 1

> Write these first and confirm they fail before T007.

- [ ] T005 [P] [US1] Test in `backend/live_view/tests/test_background_poll.py`: `GET /api/live-view` with `X-Background-Poll: 1` leaves the session `last_activity` unchanged; without the header it updates it; with `last_activity` more than 2 hours old a poll gets 401
- [ ] T006 [P] [US1] Test in `frontend/src/features/live-view/api.test.ts`: the `useLiveView` query sends header `X-Background-Poll: 1` and is configured with `refetchInterval: 3000`

### Implementation for User Story 1

- [ ] T007 [US1] Add `LiveViewResponse`, `WaitingEntry` and base `InInterviewEntry` schemas (id, candidate_name, candidate_email, candidate_phone, role, interviewer, checked_in_at, checked_in_by, interview_started_at) and fill the `GET /live-view` handler for roles `ta` and `admin`, returning `server_now` and both lists, in `backend/live_view/api.py`
- [ ] T008 [P] [US1] Add the TA/admin response types and the `useLiveView` hook (query key `['live-view']`, `refetchInterval: 3000`, header `X-Background-Poll: 1` through the `frontend/src/lib/api.ts` wrapper) in `frontend/src/features/live-view/api.ts`
- [ ] T009 [P] [US1] Build `WaitingTable` (name, role, interviewer or "None recorded", check-in time via `frontend/src/lib/time.ts`, actions slot) in `frontend/src/features/live-view/components/WaitingTable.tsx`
- [ ] T010 [P] [US1] Build `InInterviewTable` (name, role, interviewer, start time, actions slot) in `frontend/src/features/live-view/components/InInterviewTable.tsx`
- [ ] T011 [P] [US1] Build `VisitActions` (waiting: record interviewer, start interview, check out; in interview: check out) using the hooks from `frontend/src/features/checkin/api.ts`, `frontend/src/features/interview-timer/api.ts` and `frontend/src/features/checkout/api.ts`, invalidating `['live-view']` on success, in `frontend/src/features/live-view/components/VisitActions.tsx`
- [ ] T012 [US1] Build `LiveViewPage` with a search box filtering loaded entries by name, email, phone or role, and two shadcn/ui `Card` sections with empty states, in `frontend/src/features/live-view/pages/LiveViewPage.tsx`
- [ ] T013 [US1] Add the `/live-view` route guarded for `ta` and `admin` in `frontend/src/router.tsx` and its nav entry in `frontend/src/components/layout/AppShell.tsx`

**Checkpoint**: quickstart.md Scenario 1 and Scenario 4 pass.

---

## Phase 4: User Story 2 - See time remaining and extensions used (Priority: P1)

**Goal**: Each in-interview entry shows time remaining (counting down every second), extensions used and a "reminder not delivered" flag.

**Independent Test**: Start an interview; time remaining shows about 2:00:00 and counts down. After the first extension, extensions used shows 1 and time remaining resets. A failed reminder shows "reminder not delivered" until checkout. (quickstart.md Scenario 2)

### Implementation for User Story 2

- [ ] T014 [US2] Annotate `reminder_not_delivered` with `Exists(Reminder.objects.filter(visit=OuterRef("pk"), status="failed"))` in `open_visits()` in `backend/live_view/queries.py`
- [ ] T015 [US2] Add `limit_at`, `extensions_used` and `reminder_not_delivered` to `InInterviewEntry` in `backend/live_view/api.py`
- [ ] T016 [P] [US2] Add `limit_at`, `extensions_used` and `reminder_not_delivered` to the in-interview type in `frontend/src/features/live-view/api.ts`
- [ ] T017 [P] [US2] Implement `useCountdown(limitAt, serverNow)` that stores the offset between `server_now` and the local clock at each refresh and returns seconds remaining, ticking every second, in `frontend/src/features/live-view/useCountdown.ts`
- [ ] T018 [P] [US2] Build `TimeRemaining` that shows `H:MM:SS` from `useCountdown` and "Over limit" at zero or below, in `frontend/src/features/live-view/components/TimeRemaining.tsx`
- [ ] T019 [US2] Add time remaining, an extensions-used `Badge` (0, 1 or 2 of 2) and a "reminder not delivered" `Badge` to `frontend/src/features/live-view/components/InInterviewTable.tsx`

**Checkpoint**: quickstart.md Scenario 2 passes; User Story 1 still passes.

---

## Phase 5: User Story 3 - Interviewer sees their own current candidates (Priority: P2)

**Goal**: A signed-in interviewer sees only their own waiting and in-interview visits, never candidate email or phone, and can mark an in-interview one finished.

**Independent Test**: Assign two visits to interviewer A and one to B; signed in as A, only A's two visits show, with no email or phone in the page or the response. (quickstart.md Scenario 3)

### Tests for User Story 3

> Write this first and confirm it fails before T021.

- [ ] T020 [P] [US3] Test in `backend/live_view/tests/test_interviewer_view.py`: as interviewer A, `GET /api/live-view` returns only A's open visits; no entry has `candidate_email`, `candidate_phone`, `checked_in_by`, `interviewer` or `reminder_not_delivered` keys; the raw response body contains neither candidate's email nor phone; as a TA member the same visits include email and phone

### Implementation for User Story 3

- [ ] T021 [US3] Add an optional `interviewer` argument to `open_visits()` that filters `interviewer = <account>` in `backend/live_view/queries.py`
- [ ] T022 [US3] Add `InterviewerLiveViewResponse`, `InterviewerWaitingEntry` and `InterviewerInInterviewEntry` schemas without email, phone, checked-in-by, interviewer or reminder fields, and make the handler serialize through them for role `interviewer` (calling `open_visits(interviewer=request.user)`), in `backend/live_view/api.py`
- [ ] T023 [P] [US3] Add the interviewer response types and type `useLiveView` by role in `frontend/src/features/live-view/api.ts`
- [ ] T024 [P] [US3] Build `MyVisitsTable` (name, role, status, check-in time, start time, `TimeRemaining`, extensions used, "Mark finished" on in-interview rows using the finish hook from `frontend/src/features/checkout/api.ts`, invalidating `['live-view']`) in `frontend/src/features/live-view/components/MyVisitsTable.tsx`
- [ ] T025 [US3] Build `MyCandidatesPage` using `useLiveView` and `MyVisitsTable`, with an empty state, in `frontend/src/features/live-view/pages/MyCandidatesPage.tsx`
- [ ] T026 [US3] Add the `/my-candidates` route guarded for `interviewer`, redirect interviewers who open `/live-view` to `/my-candidates`, in `frontend/src/router.tsx`, and add the nav entry for interviewers in `frontend/src/components/layout/AppShell.tsx`

**Checkpoint**: quickstart.md Scenario 3 passes; User Stories 1 and 2 still pass.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T027 Run all scenarios in `specs/004-live-view/quickstart.md` and the automated checks it lists

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Needs 006 Phase 1-2, 001 and 002 in place (003 only for the checkout and finish actions).
- **Foundational (Phase 2)**: Needs Setup. Blocks all stories.
- **US1 (Phase 3)**: Needs Foundational.
- **US2 (Phase 4)**: Needs Foundational. Its frontend tasks extend files created in US1 (`api.ts`, `InInterviewTable.tsx`), so build it after US1.
- **US3 (Phase 5)**: Needs Foundational. The backend part (T020-T022) is independent of US1 and US2; the frontend part reuses `useLiveView` (T008) and `TimeRemaining` (T018).
- **Polish (Phase 6)**: Needs all stories.

### Within Each Story

- Test tasks (T005, T006, T020) before the implementation they cover; they must fail first.
- `queries.py` before `api.py`; backend endpoint before the page that shows it.
- Tasks touching the same file run in order: `backend/live_view/api.py` (T004, T007, T015, T022), `backend/live_view/queries.py` (T003, T014, T021), `frontend/src/features/live-view/api.ts` (T008, T016, T023), `frontend/src/router.tsx` (T013, T026).

### Parallel Opportunities

- T001 and T002.
- T005 and T006; then T008, T009, T010 and T011 alongside T007 (frontend and backend files are separate).
- T016, T017 and T018.
- T020 can be written at any time after Phase 2; T023 and T024 in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Test background poll does not update last_activity in backend/live_view/tests/test_background_poll.py"
Task: "Test useLiveView header and poll interval in frontend/src/features/live-view/api.test.ts"

# Then the frontend pieces, together:
Task: "useLiveView hook in frontend/src/features/live-view/api.ts"
Task: "WaitingTable in frontend/src/features/live-view/components/WaitingTable.tsx"
Task: "InInterviewTable in frontend/src/features/live-view/components/InInterviewTable.tsx"
Task: "VisitActions in frontend/src/features/live-view/components/VisitActions.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "In-interview type fields in frontend/src/features/live-view/api.ts"
Task: "useCountdown in frontend/src/features/live-view/useCountdown.ts"
Task: "TimeRemaining in frontend/src/features/live-view/components/TimeRemaining.tsx"
```

## Parallel Example: User Story 3

```bash
Task: "Interviewer view test in backend/live_view/tests/test_interviewer_view.py"
# After T022:
Task: "Interviewer types in frontend/src/features/live-view/api.ts"
Task: "MyVisitsTable in frontend/src/features/live-view/components/MyVisitsTable.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Confirm the Setup dependencies and finish Phase 1 and Phase 2.
2. Finish Phase 3 (US1).
3. Stop and validate with quickstart.md Scenarios 1 and 4: the TA team can see who is on site and act on each visit.

### Incremental Delivery

1. Setup + Foundational: endpoint reachable.
2. US1: on-site list with actions (MVP).
3. US2: time remaining, extensions, failed reminder flag. US1 and US2 together cover the full TA live view in requirements.md.
4. US3: interviewer "My candidates" page.

### Parallel Team Strategy

After Phase 2, one developer takes the backend of US3 (T020-T022) while another builds the US1 frontend; US2 follows US1 on the frontend.

---

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks.
- No task creates a model or migration: this module reads `Visit` and `Reminder` only.
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.
