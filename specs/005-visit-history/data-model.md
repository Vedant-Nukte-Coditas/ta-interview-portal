# Data Model: Visit History & Records

This module owns no tables and adds no migrations. It reads the canonical model defined in the shared design brief and created by other modules:

| Entity | Defined in | Owner | Used here for |
|--------|-----------|-------|---------------|
| `Visit` | `backend/visits/models.py` | 001 (fields added by 002 and 003) | Every history list; the only entity edited here |
| `Candidate` | `backend/visits/models.py` | 001 | Candidate email; candidate history lookup |
| `Account` | `backend/accounts/models.py` | 006 | Check-in TA, interviewer, checkout account names and roles |
| `Reminder` | `backend/interview_timer/models.py` | 002 | Reminder send times and status in the visit detail |

Field names below are the canonical names from the brief. Status is derived, never stored: waiting, in interview, checked out.

## Read models

### Visit row for TA members and admins (`VisitRowTA`)

Returned by visit history, candidate history and interviewer history. It carries every recorded field, so the detail dialog (US1 scenario 3) opens from the row without a second request.

| Field | Source |
|-------|--------|
| `id` | `Visit.id` |
| `status` | derived: `waiting` / `in_interview` / `checked_out` |
| `candidate_email` | `Candidate.email` via `Visit.candidate` |
| `candidate_name` | `Visit.candidate_name` |
| `candidate_phone` | `Visit.candidate_phone` |
| `role` | `Visit.role` |
| `checked_in_at` | `Visit.checked_in_at` (UTC, ISO 8601) |
| `checked_in_by` | `{id, name}` from `Visit.checked_in_by` |
| `interviewer` | `{id, name, is_active}` from `Visit.interviewer`, or null |
| `interview_started_at` | `Visit.interview_started_at` or null |
| `limit_at` | `Visit.limit_at` or null |
| `extensions_used` | `Visit.extensions_used` |
| `reminders` | list of `{number, attempted_at, status}` from `Reminder`, ordered by `number` |
| `checked_out_at` | `Visit.checked_out_at` or null |
| `checked_out_by` | `{id, name, role}` from `Visit.checked_out_by`, or null |
| `checked_out_by_system` | `Visit.checked_out_by_system` |
| `outcome` | `Visit.outcome` or null |
| `total_interview_time_seconds` | `Visit.total_interview_time` in whole seconds, or null |

"Checked out by" (FR-013) is shown as the account name with its role (TA member, admin or interviewer) when `checked_out_by` is set, and as "system" when `checked_out_by_system` is true.

### Visit row for interviewers (`VisitRowInterviewer`)

Returned only by `GET /api/me/past-visits`. It is a separate schema, not a filtered copy of `VisitRowTA`, so email and phone cannot be added by accident.

| Field | Source |
|-------|--------|
| `id` | `Visit.id` |
| `candidate_name` | `Visit.candidate_name` |
| `role` | `Visit.role` |
| `checked_in_at` | `Visit.checked_in_at` |
| `interview_started_at` | `Visit.interview_started_at` or null |
| `checked_out_at` | `Visit.checked_out_at` |
| `extensions_used` | `Visit.extensions_used` |
| `outcome` | `Visit.outcome` |
| `total_interview_time_seconds` | `Visit.total_interview_time` in whole seconds, or null |

Never present: `candidate_email`, `candidate_phone`, `Candidate.id`, reminders, account ids of other users.

### Page wrapper (`Page[T]`)

`{items: T[], total: int, page: int, page_size: 50}`. Pages are 1-based, 50 rows each. Used by visit history and interviewer past visits.

## Editable-after-checkout rules

Applies to `PATCH /api/visits/{id}` only (US4, FR-005, FR-006).

| Field | Editable | Rule |
|-------|----------|------|
| `Visit.candidate_name` | yes | Required, trimmed, not empty (same rule as check-in in 001) |
| `Visit.candidate_phone` | yes | Required, trimmed, not empty (same rule as check-in in 001) |
| `Visit.role` | yes | Required, trimmed, not empty |
| `Visit.interviewer` (sent as `interviewer_id`) | yes | Must be an `Account` with `role = interviewer` and `is_active = true`; null is rejected, so a visit never loses its interviewer through an edit |
| `Candidate.email` | no | Identity of the candidate; also shared by every visit of that candidate |
| `checked_in_at`, `checked_in_by` | no | |
| `interview_started_at`, `limit_at`, `extensions_used` | no | |
| `Reminder` rows | no | |
| `checked_out_at`, `checked_out_by`, `checked_out_by_system`, `outcome`, `total_interview_time` | no | |

Further rules:

- Only visits with `checked_out_at IS NOT NULL` can be edited; any other visit returns 409.
- The request schema forbids unknown keys, so a body containing any non-editable field is rejected with 400 and nothing is saved, whatever the frontend sends.
- All supplied fields are optional (partial update); at least one must be present.
- The update writes only the given columns on that one visit (`UPDATE ... WHERE id = :id AND checked_out_at IS NOT NULL`). Changing name or phone on one visit does not touch any other visit of the same candidate (001 FR-015).
- No edit history: no audit table, no "edited by" or "edited at" column, old values are not kept (FR-006).
- There is no delete operation on visits anywhere in the API (FR-004); the `PROTECT` foreign keys from 001 keep visits when related rows are touched.

## Filters

Date parameters are calendar dates (`YYYY-MM-DD`) in the office time zone (`TIME_ZONE`). A range `from..to` is inclusive and becomes the UTC half-open interval `[from 00:00 office time, (to + 1 day) 00:00 office time)` on `Visit.checked_in_at` (FR-008). Either bound may be omitted.

| Endpoint | Base set | Filters | Order |
|----------|----------|---------|-------|
| Visit history | `checked_out_at IS NOT NULL` | `from`, `to` on `checked_in_at`; `candidate`: case-insensitive substring of `Candidate.email` or `candidate_name`; `interviewer`: `interviewer_id` equals (active or deactivated); `role`: case-insensitive substring of `role`; `outcome`: one of the four outcomes (FR-009). All applied filters combine with AND. | `checked_in_at DESC, id DESC` |
| Candidate history | `Candidate.email = lower(:email)`; all visits, including an open one | none | `checked_in_at DESC, id DESC` (FR-010) |
| Interviewer history | `interviewer_id = :id AND interview_started_at IS NOT NULL` (this excludes `left_before_interview`, which never has a start time) | `from`, `to` on `checked_in_at` | `checked_in_at DESC, id DESC` |
| Interviewer past visits | `interviewer_id = signed-in account AND checked_out_at IS NOT NULL AND interview_started_at IS NOT NULL` (excludes `left_before_interview`, same rule as interviewer history) | `from`, `to` on `checked_in_at` | `checked_in_at DESC, id DESC` |

Querysets use `select_related("candidate", "checked_in_by", "interviewer", "checked_out_by")` and, for TA rows, a `prefetch_related` on the reverse relation of `Reminder.visit` so a page costs a fixed number of queries.

## Indexes relied on

All are created by module 001's migrations on `Visit` (see the brief); this module adds none.

| Index | Serves |
|-------|--------|
| `(checked_in_at)` | Visit history date range and default newest-first order |
| `(candidate, checked_in_at DESC)` | Candidate history |
| `(interviewer, checked_in_at)` | Interviewer history, interviewer filter, interviewer past visits |
| `(outcome)` | Outcome filter |
| `Candidate.email` unique | Candidate history lookup by email |
| `Reminder (visit, number)` unique (002) | Reminder prefetch per page |

The candidate and role substring filters have no index. At tens of thousands of rows a sequential scan takes milliseconds; if measurement in [quickstart.md](./quickstart.md) shows otherwise, a `pg_trgm` GIN index on `candidate_name` and `role` is the upgrade path (see research.md).
