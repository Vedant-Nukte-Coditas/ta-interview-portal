# Data Model: Live View

This module owns no tables and adds no migrations. It builds a read model from two tables owned by other modules, as defined in the shared canonical data model:

- **Visit** (`backend/visits/models.py`, module 001; fields added by 002 and 003)
- **Reminder** (`backend/interview_timer/models.py`, module 002)
- **Account** (`backend/accounts/models.py`, module 006), through `Visit.interviewer` and `Visit.checked_in_by`

## Source fields read

| Source | Field | Used for |
|--------|-------|----------|
| Visit | id | Row key; target of actions (001-003) |
| Visit | candidate → Candidate.email | Candidate email (TA/admin only) |
| Visit | candidate_name | Name in every entry |
| Visit | candidate_phone | Phone (TA/admin only) |
| Visit | role | Position interviewed for |
| Visit | checked_in_at | Check-in time; waiting order |
| Visit | checked_in_by → Account.name | Who checked the candidate in (TA/admin only) |
| Visit | interviewer → Account.id, Account.name | Interviewer (null while none recorded); interviewer filter |
| Visit | interview_started_at | Waiting vs in interview; start time |
| Visit | limit_at | Current limit; time remaining; in-interview order |
| Visit | extensions_used | Extensions used (0, 1 or 2) |
| Visit | checked_out_at | Open-visit filter (`IS NULL`) |
| Reminder | visit, status | "Reminder not delivered" flag |

## Selection rules

- **Open visit** (FR-001): `checked_out_at IS NULL`. Every open visit appears exactly once.
- **Waiting** (FR-002): open and `interview_started_at IS NULL`.
- **In interview** (FR-002): open and `interview_started_at IS NOT NULL`. The canonical CHECK constraint guarantees `interviewer` and `limit_at` are set for these rows.
- **Reminder not delivered** (FR-008): `EXISTS (SELECT 1 FROM reminder WHERE reminder.visit_id = visit.id AND reminder.status = 'failed')`. Because only open visits are listed, the flag disappears when the visit is checked out.
- **Interviewer scope** (FR-010): additionally `interviewer_id = <signed-in account id>`.
- **Ordering**: waiting by `checked_in_at` ascending; in interview by `limit_at` ascending.

All rows come from one query: the open-visit filter, `select_related` on candidate, interviewer and checked_in_by, and the `EXISTS` annotation. The split into the two lists is done in Python on the result.

## Read model: TA and admin

`LiveViewResponse`

| Field | Type | Notes |
|-------|------|-------|
| server_now | datetime (UTC, ISO 8601) | Server clock at response time |
| waiting | list of `WaitingEntry` | |
| in_interview | list of `InInterviewEntry` | |

`WaitingEntry`

| Field | Type | Source |
|-------|------|--------|
| id | int | Visit.id |
| candidate_name | string | Visit.candidate_name |
| candidate_email | string | Candidate.email |
| candidate_phone | string | Visit.candidate_phone |
| role | string | Visit.role |
| interviewer | `{id, name}` or null | Visit.interviewer |
| checked_in_at | datetime | Visit.checked_in_at |
| checked_in_by | `{id, name}` | Visit.checked_in_by |

`InInterviewEntry`: every `WaitingEntry` field (with `interviewer` never null), plus:

| Field | Type | Source |
|-------|------|--------|
| interview_started_at | datetime | Visit.interview_started_at |
| limit_at | datetime | Visit.limit_at |
| extensions_used | int (0..2) | Visit.extensions_used |
| reminder_not_delivered | bool | `EXISTS` failed Reminder |

## Read model: interviewer

`InterviewerLiveViewResponse`. These schemas declare no email, phone or checked-in-by field, so those values cannot be serialized for an interviewer.

| Field | Type | Notes |
|-------|------|-------|
| server_now | datetime | |
| waiting | list of `InterviewerWaitingEntry` | own visits only |
| in_interview | list of `InterviewerInInterviewEntry` | own visits only |

`InterviewerWaitingEntry`: id, candidate_name, role, checked_in_at.

`InterviewerInInterviewEntry`: id, candidate_name, role, checked_in_at, interview_started_at, limit_at, extensions_used.

Status (FR-010) is given by which list an entry is in.

## Derived in the browser

| Value | Rule |
|-------|------|
| Time remaining | `limit_at - (local clock + (server_now - local clock at receipt))`, updated every second; shown as "Over limit" when zero or less |

## Indexes relied on (all created by module 001)

| Index | Used by |
|-------|---------|
| partial `(checked_in_at) WHERE checked_out_at IS NULL` | Open-visit query for TA/admin; keeps it fast as history grows |
| `(interviewer, checked_in_at)` | Interviewer-scoped query |
| Reminder unique `(visit, number)` | `EXISTS` lookup of failed reminders per visit |

No new index is needed.
