# Data Model: Visit Checkout & Outcome

This module creates no new table. It adds checkout fields to `Visit` (`backend/visits/models.py`), following the canonical data model in the shared design. `Visit` is created by module 001, whose migration already includes the nullable columns `interview_started_at` and `checked_out_at`; `limit_at` and `extensions_used` come from module 002. This module's migration adds four columns and the check constraints. All times are stored in UTC.

## Fields read by this module (owned by other modules)

| Field | Owner | Used for |
|-------|-------|----------|
| `Visit.interview_started_at` | 001 (column), written by 002 | Waiting or in interview; start of total interview time |
| `Visit.extensions_used` | 002 | Eligibility for system checkout only (must be 2); not used for a person's outcome |
| `Visit.limit_at` | 002 | Checkout time for automatic checkout |
| `Visit.checked_out_at` | 001 (column), written only by this module | Null while the visit is open. Set once by `checkout_visit`, never edited afterwards (005 cannot edit it). Its value per outcome is in the decision rules below. |
| `Visit.interviewer` | 001 | Who may mark the interview finished |
| `Candidate.email` (via `Visit.candidate`) | 001 | Never included in any response from this module |
| `Visit.candidate_phone` | 001 | Never included in any response from this module |

## Fields added by this module

| Field | Type | Null | Default | Rule |
|-------|------|------|---------|------|
| `Visit.checked_out_by` | `ForeignKey(Account, on_delete=PROTECT, related_name="+")` | yes | null | The TA member, admin or interviewer who checked out. Null for open visits and for system checkouts. |
| `Visit.checked_out_by_system` | `BooleanField` | no | `False` | `True` only for automatic checkout after the second extension. |
| `Visit.outcome` | `CharField(max_length=40, choices=Outcome)` | yes | null | One of the four values below. Null while open. Never chosen by a person. |
| `Visit.total_interview_time` | `DurationField` (PostgreSQL `interval`) | yes | null | `checked_out_at - interview_started_at` for visits that reached interview; null for `left_before_interview` and for open visits. |

**Outcome** (`Visit.Outcome`, Django `TextChoices` in `backend/visits/models.py`):

| Value | Label |
|-------|-------|
| `finished_within_limit` | Finished within the 2 hours |
| `finished_during_extension` | Finished during an extension |
| `auto_checkout_after_second_extension` | Checked out automatically after the second extension ran out |
| `left_before_interview` | Left before the interview started |

## Constraints (database)

Named so that tests and migrations can refer to them:

| Name | Definition |
|------|-----------|
| `visit_outcome_valid` | `outcome IS NULL OR outcome IN ('finished_within_limit', 'finished_during_extension', 'auto_checkout_after_second_extension', 'left_before_interview')` |
| `visit_outcome_iff_checked_out` | `(outcome IS NULL) = (checked_out_at IS NULL)` |
| `visit_checked_out_by_one_actor` | `checked_out_at IS NULL AND checked_out_by_id IS NULL AND NOT checked_out_by_system` OR `checked_out_at IS NOT NULL AND ((checked_out_by_id IS NOT NULL) <> checked_out_by_system)` |
| `visit_total_time_matches_outcome` | `(total_interview_time IS NULL) = (outcome IS NULL OR outcome = 'left_before_interview')` |

The canonical model's open-visit uniqueness (partial unique on `candidate WHERE checked_out_at IS NULL`, owned by 001) is what lets a closed candidate check in again; this module only sets `checked_out_at`.

## Index

- `(outcome)`, for the history filter in module 005. The partial indexes on `checked_out_at IS NULL` belong to 001 and 002.

## Outcome decision rules

Evaluated inside `checkout_visit` on the locked row, in this order:

| # | Who checks out | Visit state at checkout | `outcome` | `checked_out_at` | `total_interview_time` |
|---|----------------|-------------------------|-----------|------------------|------------------------|
| 1 | anyone | already checked out | refused: `AlreadyCheckedOut` (409), nothing written | unchanged | unchanged |
| 2 | system | in interview, `extensions_used = 2`, `limit_at <= now` | `auto_checkout_after_second_extension` | `limit_at` | `limit_at - interview_started_at` (2h30m) |
| 3 | system | any other open state | refused: `ValueError`, nothing written | unchanged | unchanged |
| 4 | account | waiting (`interview_started_at IS NULL`) | `left_before_interview` | now | null |
| 5 | account | in interview, `now <= interview_started_at + 2h` | `finished_within_limit` | now | now - `interview_started_at` |
| 6 | account | in interview, `now > interview_started_at + 2h` | `finished_during_extension` | now | now - `interview_started_at` |

Who may act as "account" is decided by the endpoint, not by the function (see [contracts/api.md](./contracts/api.md)): TA members and admins for any open visit; the visit's own interviewer for an in-interview visit only.

Why rules 5-6 use elapsed time and not `extensions_used`: the 002 worker runs every 15 seconds, so for a few seconds after `interview_started_at + 2h` a visit can still show `extensions_used = 0`. A person checking out in that window has gone past the permitted 2 hours, so the outcome is `finished_during_extension`. The boundary is inclusive: checkout exactly at start + 2h is `finished_within_limit`. This agrees with the module 002 plan and with spec.md FR-003.

Other consequence: if a person checks out a visit with 2 extensions after `limit_at` but before the worker reaches it, the person's checkout wins (first recorded), the outcome is `finished_during_extension`, and total time can slightly exceed 2h30m.

## State transitions

Status is derived, not stored (canonical model): waiting, in interview, checked out.

```text
waiting      --checkout (TA/admin)-------------------------> checked_out  [left_before_interview]
in_interview --checkout (TA/admin) or finish (interviewer)--> checked_out  [finished_within_limit | finished_during_extension]
in_interview --system (2 extensions, limit reached)---------> checked_out  [auto_checkout_after_second_extension]
checked_out  --any checkout-------------------------------->  refused (409) / skipped (worker)
```

`checked_out` is terminal. No field written by this module changes after checkout.
