# Data Model: Interview Timer & Extensions

Only the fields and tables this module adds are described here. The full model is the canonical data model in the shared design; `Visit` is created by module 001 and closed by module 003.

All times are stored in UTC and set from database time (`now()`).

## Visit (changed)

File: `backend/visits/models.py`. Module 001's migration already creates `interview_started_at` and `checked_out_at` as nullable columns (its open-visit index and interviewer lock need them). This module's migration `backend/visits/migrations/0002_visit_interview_timer.py` (numbered after 001's last migration) adds only `limit_at` and `extensions_used`.

| Field | Type | Null | Default | Rule |
|-------|------|------|---------|------|
| `interview_started_at` | datetime | yes | null | Column created by module 001. This module writes it: set once, by `POST /api/visits/{id}/start`, never changed afterwards. |
| `limit_at` | datetime | yes | null | Set to `interview_started_at + 2h` on start. Each extension adds 15 minutes to the previous `limit_at` (not to the current time). |
| `extensions_used` | small integer | no | 0 | 0, 1 or 2. Only the worker increments it. |

### Constraints and indexes added by this module

- `CHECK (extensions_used BETWEEN 0 AND 2)`
- `CHECK (interview_started_at IS NULL OR interviewer_id IS NOT NULL)` is created by module 001's migration (`visit_started_needs_interviewer`); this module relies on it and does not add it again.
- Partial index on `(limit_at) WHERE checked_out_at IS NULL AND interview_started_at IS NOT NULL` (the worker's due-visit query).

Derived from these fields, so `limit_at` is always one of: `start + 2h` (0 extensions), `start + 2h15m` (1), `start + 2h30m` (2).

### State transitions (this module's part)

Status is derived (no column): waiting = `interview_started_at IS NULL AND checked_out_at IS NULL`; in interview = `interview_started_at IS NOT NULL AND checked_out_at IS NULL`; checked out = `checked_out_at IS NOT NULL`.

```text
waiting (interviewer set)
   | start: interview_started_at = now(), limit_at = now() + 2h, extensions_used = 0
   v
in interview, 0 extensions
   | worker, limit_at <= now(): extensions_used = 1, limit_at += 15m, Reminder 1
   v
in interview, 1 extension
   | worker, limit_at <= now(): extensions_used = 2, limit_at += 15m, Reminder 2
   v
in interview, 2 extensions
   | worker, limit_at <= now(): checkout_visit(by_system=True), checked_out_at = limit_at
   v
checked out (outcome auto_checkout_after_second_extension, total 2h30m)
```

A person can check the visit out (module 003) from any in-interview state; after that the worker never touches it.

Guards:

- Start applies only when `interviewer_id IS NOT NULL AND interview_started_at IS NULL AND checked_out_at IS NULL`. The interviewer does not need to be active: one deactivated after being assigned can still take the interview.
- Extension `n -> n+1` applies only when `checked_out_at IS NULL AND extensions_used = n` (n is 0 or 1).

## Reminder (new)

File: `backend/interview_timer/models.py`. Migration `backend/interview_timer/migrations/0001_initial.py`.

| Field | Type | Null | Rule |
|-------|------|------|------|
| `id` | auto | no | |
| `visit` | FK `Visit`, `on_delete=PROTECT` | no | |
| `number` | small integer | no | 1 or 2; equals the visit's `extensions_used` after the extension that created it. |
| `attempted_at` | datetime | no | Database time of the extension transaction. |
| `status` | text | no | `sent` or `failed`. |

Constraints:

- Unique `(visit, number)`.
- `CHECK (number IN (1, 2))`
- `CHECK (status IN ('sent', 'failed'))`

Lifecycle: the row is inserted with `status = failed` in the same transaction as the extension, then updated to `sent` after the email is accepted by the SMTP server. A crash between the two leaves `failed`, which the live view flags so the TA team can tell the candidate in person. Failed reminders are not retried. A reminder whose step runs more than 1 minute after the limit it crossed (catch-up after an outage) is never sent and stays `failed`, meaning not delivered.

Read by module 004 (`EXISTS` a failed reminder on an open visit gives the "reminder not delivered" flag) and module 005 (history).
