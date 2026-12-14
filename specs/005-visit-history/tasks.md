---

description: "Task list for Visit History & Records"
---

# Tasks: Visit History & Records

**Input**: Design documents from `specs/005-visit-history/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: Only for the high-risk rules of this module named in the shared design brief: candidate email and phone never sent to interviewers (US3a) and non-editable fields rejected on edit (US4). Each test task comes before the implementation it covers and must fail first.

**Organization**: Tasks are grouped by the user stories in spec.md (US1, US2, US3, US3a, US4) so each story can be built and checked on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md (US1, US2, US3, US3a, US4)
- Paths are relative to the repository root, following plan.md

---

## Phase 1: Setup

**Purpose**: Hook the `history` app into the project created by module 006.

Depends on 006 Phase 1-2 (project setup and auth), on 001 (`Visit`, `Candidate`, interviewer accounts, `Visit` indexes) and on 003 (checkout fields and outcome). `Reminder` from 002 is read for the visit detail. None of that work is repeated here.

- [ ] T001 Confirm the prerequisites are in place: `Visit` and `Candidate` with the indexes listed in data-model.md "Indexes relied on" in backend/visits/models.py, the 002/003 fields in backend/visits/migrations/, `Reminder` in backend/interview_timer/models.py, and the role check from backend/accounts/
- [ ] T002 Create the Django app in backend/history/__init__.py and backend/history/apps.py, and add `"history"` to `INSTALLED_APPS` in backend/portal/settings.py
- [ ] T003 Create an empty Ninja `Router` in backend/history/api.py and mount it in backend/portal/api.py (paths declared in full, e.g. `/visits/history`, per plan.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared schemas, query helpers and table component used by every TA history view.

- [ ] T004 [P] Add `AccountRef`, `InterviewerRef`, `ReminderOut`, `VisitRowTA` and generic `Page` (50 per page) schemas in backend/history/schemas.py, as defined in data-model.md "Read models" (`VisitRowTA` fields, derived `status`, `total_interview_time_seconds` from `Visit.total_interview_time`)
- [ ] T005 [P] Add `office_date_range(from, to)` (office `TIME_ZONE` dates to a UTC half-open interval on `Visit.checked_in_at`), `ta_base_queryset()` (select_related on candidate, checked_in_by, interviewer, checked_out_by; prefetch of `Reminder` rows) and `paginate(qs, page)` in backend/history/queries.py, per data-model.md "Filters"
- [ ] T006 Add a TA/admin guard for the history router using the 006 role check (403 for interviewers) in backend/history/api.py
- [ ] T007 [P] Add response types (`VisitRowTA`, `Page`, `Outcome`) and outcome display labels in frontend/src/features/history/api.ts, using the fetch wrapper from frontend/src/lib/api.ts
- [ ] T008 [P] Create `VisitTable` (TanStack Table, server paging, office-time formatting via frontend/src/lib/time.ts, "checked out by" shown as name with role or "system") in frontend/src/features/history/components/VisitTable.tsx

**Checkpoint**: Shared backend and frontend building blocks ready; user stories can start.

---

## Phase 3: User Story 1 - Browse and filter visit history (Priority: P1) MVP

**Goal**: TA members and admins list checked-out visits and filter them by check-in date range, candidate, interviewer, role and outcome; opening a row shows every recorded field.

**Independent Test**: With several closed visits, filter by a date range and outcome; only matching visits are listed (quickstart.md Scenario 1).

### Implementation for User Story 1

- [ ] T009 [US1] Implement `visit_history(filters)` in backend/history/queries.py: checked-out visits only, AND-combined filters on `Visit.checked_in_at`, `Candidate.email`/`Visit.candidate_name` substring, `Visit.interviewer`, `Visit.role` substring and `Visit.outcome` (four values), ordered `checked_in_at DESC, id DESC`, per data-model.md "Filters"
- [ ] T010 [US1] Add `HistoryFilterIn` query schema (`from`, `to`, `candidate`, `interviewer`, `role`, `outcome`, `page`; 400 when `from` is after `to`) in backend/history/schemas.py
- [ ] T011 [US1] Implement `GET /api/visits/history` returning `Page[VisitRowTA]` in backend/history/api.py, per contracts/api.md
- [ ] T012 [US1] Add `useVisitHistory(filters)` TanStack Query hook keyed by the filter values in frontend/src/features/history/api.ts
- [ ] T013 [P] [US1] Create `HistoryFilters` bound to React Router search params (shadcn/ui Calendar date range; interviewer select listing active and deactivated interviewers from `GET /api/interviewers?active=true` and `?active=false`; outcome select with the four outcomes; candidate and role text) in frontend/src/features/history/components/HistoryFilters.tsx
- [ ] T014 [P] [US1] Create `VisitDetailDialog` showing every `VisitRowTA` field, including check-in TA, checked-out-by, extensions used and each reminder's send time and status, in frontend/src/features/history/components/VisitDetailDialog.tsx
- [ ] T015 [US1] Create `VisitHistoryPage` (filters, table, detail dialog, total count, "No visits found" when empty) in frontend/src/features/history/pages/VisitHistoryPage.tsx
- [ ] T016 [US1] Add the `/history` route with the TA/admin guard in frontend/src/router.tsx and a "History" nav entry for TA and admin in frontend/src/components/layout/AppShell.tsx

**Checkpoint**: Visit history works on its own and can be demonstrated.

---

## Phase 4: User Story 2 - Candidate history (Priority: P2)

**Goal**: All visits of one candidate email, newest first.

**Independent Test**: Check in the same candidate on two days; their candidate history lists both visits (quickstart.md Scenario 3).

### Implementation for User Story 2

- [ ] T017 [US2] Implement `candidate_visits(email)` (lowercased `Candidate.email`, all visits including an open one, newest first) in backend/history/queries.py
- [ ] T018 [US2] Implement `GET /api/candidates/{email}/visits` (404 for an unknown email) in backend/history/api.py, per contracts/api.md
- [ ] T019 [US2] Add `useCandidateVisits(email)` hook in frontend/src/features/history/api.ts
- [ ] T020 [US2] Create `CandidateHistoryPage` (reuses `VisitTable` and `VisitDetailDialog`) in frontend/src/features/history/pages/CandidateHistoryPage.tsx
- [ ] T021 [US2] Add the `/history/candidates/:email` route in frontend/src/router.tsx and link the candidate cell to it in frontend/src/features/history/components/VisitTable.tsx

**Checkpoint**: Candidate history works independently of US3 and US3a.

---

## Phase 5: User Story 3 - Interviewer history (Priority: P2)

**Goal**: Pick an interviewer and a day or date range and see the visits that interviewer took.

**Independent Test**: Pick an interviewer and a date; only the visits that interviewer took on that date are listed, and `left_before_interview` visits are not (quickstart.md Scenario 4).

### Implementation for User Story 3

- [ ] T022 [US3] Implement `interviewer_visits(interviewer_id, from, to)` filtering `Visit.interviewer` and `Visit.interview_started_at IS NOT NULL` (excludes `left_before_interview`) in backend/history/queries.py, per data-model.md "Filters"
- [ ] T023 [US3] Implement `GET /api/interviewers/{id}/visits` (404 when the id is not an interviewer account; active or deactivated accepted) in backend/history/api.py, per contracts/api.md
- [ ] T024 [US3] Add `useInterviewerVisits(id, from, to)` hook in frontend/src/features/history/api.ts
- [ ] T025 [US3] Create `InterviewerHistoryPage` (interviewer picker including deactivated interviewers, single day or date range kept in search params) in frontend/src/features/history/pages/InterviewerHistoryPage.tsx
- [ ] T026 [US3] Add the `/history/interviewers` route in frontend/src/router.tsx and an "Interviewer history" nav entry for TA and admin in frontend/src/components/layout/AppShell.tsx

**Checkpoint**: Interviewer history works independently.

---

## Phase 6: User Story 3a - Interviewer sees their own past candidates (Priority: P2)

**Goal**: A signed-in interviewer sees only their own checked-out visits, newest first, filterable by check-in date, never with candidate email or phone, and cannot reach TA history or edit.

**Independent Test**: Signed in as an interviewer, the past list shows only their own checked-out visits, with no email or phone (quickstart.md Scenario 5).

### Tests for User Story 3a (write first, must fail)

- [ ] T027 [US3a] Test in backend/history/tests/test_interviewer_privacy.py that `GET /api/me/past-visits` returns only checked-out visits whose `Visit.interviewer` is the signed-in account and whose `Visit.interview_started_at` is set (a `left_before_interview` visit assigned to them is absent), newest first, and that no item has a `candidate_email` or `candidate_phone` key (seed values that would be visible if leaked)
- [ ] T028 [US3a] Test in backend/history/tests/test_interviewer_privacy.py that an interviewer gets 403 from `GET /api/visits/history`, `GET /api/candidates/{email}/visits`, `GET /api/interviewers/{id}/visits` and `PATCH /api/visits/{id}`, and that a TA member gets 403 from `GET /api/me/past-visits`

### Implementation for User Story 3a

- [ ] T029 [US3a] Add the separate `VisitRowInterviewer` schema (fields listed in data-model.md "Visit row for interviewers"; no email, phone or reminders) in backend/history/schemas.py
- [ ] T030 [US3a] Implement `my_past_visits(account, from, to)` filtering `Visit.interviewer = account`, `Visit.checked_out_at IS NOT NULL` and `Visit.interview_started_at IS NOT NULL` in backend/history/queries.py, per data-model.md "Filters", without selecting `Candidate.email` or `Visit.candidate_phone`
- [ ] T031 [US3a] Implement `GET /api/me/past-visits` (interviewer role only, `response=Page[VisitRowInterviewer]`) in backend/history/api.py, per contracts/api.md
- [ ] T032 [US3a] Add the `VisitRowInterviewer` type and `useMyPastVisits(from, to, page)` hook in frontend/src/features/history/api.ts
- [ ] T033 [US3a] Create `MyPastVisitsPage` (date range filter, table of name, role, check-in, start, checkout, extensions, outcome, total time; no edit action) in frontend/src/features/history/pages/MyPastVisitsPage.tsx
- [ ] T034 [US3a] Add the interviewer-only `/my/past-visits` route in frontend/src/router.tsx and a "My past candidates" nav entry for interviewers in frontend/src/components/layout/AppShell.tsx

**Checkpoint**: T027 and T028 pass; interviewers see their own history only.

---

## Phase 7: User Story 4 - Edit a closed visit (Priority: P3)

**Goal**: A TA member or admin corrects candidate name, phone, role or interviewer on a checked-out visit; nothing else can change and nothing is logged.

**Independent Test**: Edit a field on a checked-out visit; the change is saved and shown everywhere (quickstart.md Scenario 6).

### Tests for User Story 4 (write first, must fail)

- [ ] T035 [US4] Test in backend/history/tests/test_edit_rules.py that `PATCH /api/visits/{id}` returns 400 and leaves the row unchanged for each non-editable field in data-model.md "Editable-after-checkout rules" (`candidate_email`, `checked_in_at`, `checked_in_by`, `interview_started_at`, `limit_at`, `extensions_used`, `checked_out_at`, `checked_out_by`, `checked_out_by_system`, `outcome`, `total_interview_time`), for an unknown key, for an empty body, and for a mix of an editable and a non-editable field
- [ ] T036 [US4] Test in backend/history/tests/test_edit_rules.py that PATCH returns 409 for waiting and in-interview visits; 400 for `interviewer_id` null, a deactivated interviewer or a non-interviewer account; and that a valid edit changes only the target visit, leaving other visits of the same candidate as they were

### Implementation for User Story 4

- [ ] T037 [US4] Add `VisitEditIn` (all optional, `extra="forbid"`, trimmed non-empty strings, at least one field) for data-model.md `Visit.candidate_name`, `Visit.candidate_phone`, `Visit.role` and `Visit.interviewer` (as `interviewer_id`) in backend/history/schemas.py
- [ ] T038 [US4] Implement `PATCH /api/visits/{id}` in backend/history/api.py: validate `interviewer_id` as an active interviewer account, apply a guarded update on `Visit.checked_out_at IS NOT NULL` touching only the given columns, return 404/409 when no row matched, return the updated `VisitRowTA`; no logging of the edit
- [ ] T039 [US4] Add `useEditVisit()` mutation that invalidates every history query on success in frontend/src/features/history/api.ts
- [ ] T040 [US4] Create `EditVisitDialog` (React Hook Form + Zod with only the four fields; interviewer picker from `GET /api/interviewers?active=true`; shows 400/409 messages) in frontend/src/features/history/components/EditVisitDialog.tsx
- [ ] T041 [US4] Show an "Edit" action for TA and admin on checked-out visits only, opening `EditVisitDialog`, in frontend/src/features/history/components/VisitDetailDialog.tsx

**Checkpoint**: T035 and T036 pass; edits show in every history view.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T042 Create the `seed_history` management command (`--years`, `--visits-per-month`; test accounts with the password from `SEED_PASSWORD`; all four outcomes, 0-2 extensions, reminder rows, returning candidates; bulk inserts) in backend/history/management/commands/seed_history.py
- [ ] T043 Check that backend/history/api.py has no DELETE route and that frontend/src/features/history/ has no download, file or print-to-file action (FR-004, FR-007)
- [ ] T044 Run every scenario in specs/005-visit-history/quickstart.md, including the 3-second timing with five years of seeded data, and fix any failure

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Needs 006 Phase 1-2, 001 and 003 finished (002 for reminder data).
- **Foundational (Phase 2)**: Needs Setup. Blocks all user stories.
- **User stories (Phases 3-7)**: Each needs Foundational only. In priority order: US1 (P1), then US2, US3, US3a (P2), then US4 (P3).
- **Polish (Phase 8)**: T042 can start any time after Setup; T044 needs every story it validates.

### User Story Dependencies

- **US1**: No dependency on other stories.
- **US2**: Independent. T021 adds a link in `VisitTable.tsx`, which exists from Phase 2.
- **US3**: Independent.
- **US3a**: Independent of US1-US3, except that T028 also checks the US1-US3 and US4 routes; it can be written first but passes only once those routes exist.
- **US4**: Backend independent. T041 edits `VisitDetailDialog.tsx` from US1 (T014).

### Within Each Story

- Tests (US3a, US4) before implementation, failing first.
- schemas.py and queries.py before api.py; api.ts hook before the page; page before the route.
- backend/history/api.py, backend/history/queries.py, backend/history/schemas.py and frontend/src/features/history/api.ts are touched by several stories: tasks on the same file run one after another.

### Parallel Opportunities

- T004, T005, T007, T008 (different files).
- In US1: T013 and T014 alongside the backend tasks T009-T011.
- Backend work of one story alongside frontend work of another, since they touch different files.
- T042 (seed command) alongside any story.

---

## Parallel Example: User Story 1

```bash
# Backend developer, in order:
Task: "T009 Implement visit_history(filters) in backend/history/queries.py"
Task: "T010 Add HistoryFilterIn query schema in backend/history/schemas.py"
Task: "T011 Implement GET /api/visits/history in backend/history/api.py"

# Frontend developer, at the same time:
Task: "T013 Create HistoryFilters in frontend/src/features/history/components/HistoryFilters.tsx"
Task: "T014 Create VisitDetailDialog in frontend/src/features/history/components/VisitDetailDialog.tsx"
```

## Parallel Example: User Story 3a

```bash
# Tests first (same file, in order), then:
Task: "T029 Add VisitRowInterviewer in backend/history/schemas.py"
Task: "T032 Add useMyPastVisits in frontend/src/features/history/api.ts"   # parallel with T029-T031
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup and Phase 2 Foundational.
2. Phase 3 (US1).
3. Stop and validate with quickstart.md Scenario 1 and Scenario 2 (seed data from T042).

### Incremental Delivery

1. Setup + Foundational.
2. US1: visit history (MVP).
3. US2, US3 and US3a in any order; each is checked with its quickstart scenario.
4. US4: editing closed visits.
5. Polish: T043 and the full quickstart run (T044).

### Parallel Team Strategy

After Foundational, one developer takes the backend of US1-US3a while another builds their pages; US4 follows once `VisitDetailDialog` (T014) exists.

---

## Notes

- Do not add a delete endpoint, an export, or an edit log; the spec rules them out.
- Interviewer responses must use `VisitRowInterviewer`, never `VisitRowTA` with fields removed.
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.
