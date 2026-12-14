# Data Model: Visit Check-in

This document covers only what module 001 creates or changes. It follows the canonical model in the shared design. Fields added by modules 002 and 003 are listed for orientation and are not created here.

## Candidate (`backend/visits/models.py`) - created by 001

| Field | Type | Rules |
|-------|------|-------|
| id | bigint, primary key | |
| email | varchar(254) | Required. Unique. Stored lowercase: trimmed and lowercased before every lookup and insert. CHECK `email = LOWER(email)` |

- One candidate has many visits.
- Created on the first check-in with a new email (FR-013). Never updated or deleted by this module.
- Name and phone are not stored on the candidate. They live on each visit (FR-015).

## Visit (`backend/visits/models.py`) - created by 001

### Fields created by 001

| Field | Type | Rules |
|-------|------|-------|
| id | bigint, primary key | |
| candidate | FK Candidate, `on_delete=PROTECT` | Required |
| candidate_name | varchar(200) | Required, trimmed, not blank. As entered on this visit |
| candidate_phone | varchar(32) | Required, trimmed, not blank. As entered on this visit. No format rule beyond non-blank (the spec defines none) |
| role | varchar(200) | Required, trimmed, not blank. Position interviewed for |
| checked_in_at | timestamptz | Set by the server at check-in (UTC). Never taken from the client |
| checked_in_by | FK Account, `on_delete=PROTECT` | The signed-in TA member or admin who checked the candidate in |
| interviewer | FK Account, `on_delete=PROTECT`, null | Null while no interviewer is recorded. When set, must reference an account with `role = interviewer` and `is_active = true` at the moment it is set (checked in the service; a later deactivation does not clear it) |
| interview_started_at | timestamptz, null | Created by 001 so the interviewer lock can be enforced. Written only by 002 |
| checked_out_at | timestamptz, null | Created by 001 so open-visit uniqueness can be enforced. Written only by 003 |

### Fields added later (not created here)

- 002: `limit_at`, `extensions_used` (with CHECK 0..2 and the partial index on `limit_at`).
- 003: `checked_out_by`, `checked_out_by_system`, `outcome`, `total_interview_time` (with the outcome and checked-out-by CHECKs and the index on `outcome`).

### Constraints created by 001

| Name | Definition | Enforces |
|------|------------|----------|
| `visit_one_open_per_candidate` | `UNIQUE (candidate_id) WHERE checked_out_at IS NULL` (Django `UniqueConstraint` with `condition`) | FR-016, SC-005, including two simultaneous check-ins |
| `visit_started_needs_interviewer` | `CHECK (interview_started_at IS NULL OR interviewer_id IS NOT NULL)` | SC-003. The 002 start endpoint also checks this |

One foreign key column for the interviewer means a visit can never hold more than one (FR-008, SC-004).

### Indexes created by 001

- `(candidate_id, checked_in_at DESC)`: last-visit pre-fill and candidate history (005).
- `(checked_in_at)`: history date filters (005).
- `(interviewer_id, checked_in_at)`: interviewer history (005).
- `(checked_in_at) WHERE checked_out_at IS NULL`: open visits for the live view (004).

The partial unique constraint also serves "open visit for this candidate" lookups.

### Derived status (no column)

| Status | Condition |
|--------|-----------|
| waiting | `interview_started_at IS NULL AND checked_out_at IS NULL` |
| in_interview | `interview_started_at IS NOT NULL AND checked_out_at IS NULL` |
| checked_out | `checked_out_at IS NOT NULL` |

### State transitions

```text
(none) --check-in (001)--> waiting
waiting --assign/replace interviewer (001)--> waiting      (interviewer set or replaced)
waiting --start (002, needs interviewer)--> in_interview   (interviewer locked from here)
waiting --checkout (003)--> checked_out                    (outcome left_before_interview)
in_interview --checkout (003, by TA, interviewer or system)--> checked_out
```

- Interviewer changes through 001 are allowed only in `waiting`. The guarded update `UPDATE visit SET interviewer_id = ? WHERE id = ? AND interview_started_at IS NULL AND checked_out_at IS NULL` affects 0 rows in any other state, and the API answers 409.
- After checkout, only module 005 may change the interviewer (FR-010).

## Account (`backend/accounts/models.py`) - owned by 006, used by 001

This module creates no columns on `Account`. It creates, edits and toggles rows with `role = interviewer`:

| Action | Effect on Account |
|--------|-------------------|
| Add interviewer | Insert `email` (lowercase), `name`, `role = interviewer`, `is_active = true`, unusable password. Same transaction; invite sent on commit |
| Edit interviewer | Update `name` and/or `email` (lowercase). Password unchanged. If the account has no usable password and the email changed, a new invite goes to the new email on commit |
| Deactivate | `is_active = false`. The 006 session middleware returns 401 on the user's next request |
| Reactivate | `is_active = true` |
| Delete | Not offered. Visit foreign keys use `PROTECT` |

- Uniqueness of email across all roles comes from the unique constraint on `Account.email` (006). A collision on insert or update is reported as 409 "email already in use".
- Every interviewer endpoint matches only `role = interviewer`. An id belonging to a TA member or admin returns 404, so these endpoints cannot change other roles.
