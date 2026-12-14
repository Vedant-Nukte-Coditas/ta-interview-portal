# Research: Visit Checkout & Outcome

Portal stack: Django + Django Ninja (JSON API), PostgreSQL and one background worker on the backend; React + TypeScript (Vite), Tailwind CSS + shadcn/ui, TanStack Query, React Router and React Hook Form + Zod on the frontend.


## What this module needs

- Checkout by a TA member, by the interviewer (marking the interview finished) or by "system" (module 002).
- The outcome set by the portal from the visit's state, never chosen by a person.
- Total interview time recorded, empty if the interview never started.
- A TA member can check a candidate out in under 15 seconds (SC-001).
- A visit closes once only, even when two checkouts arrive at the same moment.

## Backend choices

| Need | Choice | Reason |
|------|--------|--------|
| One checkout path | A single checkout function (`services.py`) used by the TA endpoint, the interviewer endpoint and the worker | The outcome and total time are worked out in one place, so all three ways of checking out agree. |
| Close once only | `UPDATE visit SET ... WHERE id = %s AND checked_out_at IS NULL`, then check the row count | The first checkout wins. A second one changes nothing and gets 409 "already checked out". No application-level lock is needed. |
| Outcome | Worked out from `interview_started_at`, `extensions_used` and who checked out | Follows the rule that TA never picks the outcome. A PostgreSQL `CHECK` constraint limits it to the four allowed values. |
| Total time | `checked_out_at - interview_started_at`, stored when the visit closes | Stored once, so history lists and filters never recalculate it. |
| Interviewer can only finish their own interview | Permission check in the endpoint: the visit's interviewer account must be the signed-in user | Interviewers cannot close someone else's visit. |

## Frontend choices

| Need | Choice | Reason |
|------|--------|--------|
| Fast checkout | A checkout button on each live view row, with a shadcn/ui `AlertDialog` to confirm | Two clicks, well under 15 seconds, and no accidental checkouts. |
| Interviewer "mark finished" | Same button on the interviewer's own live view rows | One component for both roles. |
| Updating the screen | TanStack Query mutation that invalidates the live view query on success | The row leaves the live view at once, without waiting for the next refresh. |
| Already checked out | Show the 409 message in a toast (shadcn/ui `Sonner`) | Explains why nothing changed when someone else got there first. |

## Data notes

- `Visit`: `checked_out_at`, `checked_out_by` (account FK, empty for system), `checked_out_by_system` (boolean), `outcome`, `total_interview_time`.
- A `CHECK` constraint: on a closed visit, exactly one of `checked_out_by` or `checked_out_by_system` is set.

## Not used, and why

- No state machine library: there are four outcomes and one transition into "checked out"; a few lines of code cover it.
- No optimistic update: the server works out the outcome, so the UI waits for its answer.

## Added during planning

| Need | Choice | Reason |
|------|--------|--------|
| Outcome inputs stay fixed while the outcome is worked out | Read the visit with `SELECT ... FOR UPDATE` in the same transaction, then run the guarded `UPDATE ... WHERE checked_out_at IS NULL` | The outcome depends on `interview_started_at` and `extensions_used`, which 002 can change (start, extension) at the same moment. The row lock keeps them fixed until the checkout commits; the guarded update still decides who closes the visit first. The 002 worker already holds this lock when it calls the function, so the call works inside its transaction. |
| System checkout time | `checked_out_at = limit_at`, set inside `checkout_visit` when `by_system=True` | The function signature in the shared design has no time argument, and FR-006 requires the limit time even after an outage. |
| Outcome of a person's checkout | Elapsed time: `checked_out_at <= interview_started_at + 2h` gives "finished within the 2 hours", otherwise "finished during an extension"; `extensions_used` is not read | The worker applies extensions up to 15 seconds after the limit, so the extension count can lag the clock. Elapsed time gives the right outcome in that window and matches the module 002 plan. |
