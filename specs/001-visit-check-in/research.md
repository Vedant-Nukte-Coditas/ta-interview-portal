# Research: Visit Check-in

Portal stack: Django + Django Ninja (JSON API), PostgreSQL and one background worker on the backend; React + TypeScript (Vite), Tailwind CSS + shadcn/ui, TanStack Query, React Router and React Hook Form + Zod on the frontend.


## What this module needs

- A check-in form with required fields and email validation (FR-001 to FR-003).
- Name and phone pre-filled from a returning candidate's last visit (FR-014).
- No candidate with more than one open visit, ever (FR-016, SC-005).
- An interviewer list with unique emails, shared with login accounts (FR-011, FR-011a).
- The interviewer locked once the interview starts.

## Backend choices

| Need | Choice | Reason |
|------|--------|--------|
| Check-in endpoint and validation | Django Ninja endpoint with a Pydantic schema | Required fields and email format are checked on the server, whatever the frontend sends. Errors come back per field. |
| One open visit per candidate | PostgreSQL partial unique index: `UNIQUE (candidate_id) WHERE checked_out_at IS NULL` | The database refuses a second open visit even when two TA members submit at the same moment. The endpoint catches the `IntegrityError` and returns 409 "already on site". |
| Pre-fill lookup | `GET /api/candidates/{email}/last-visit` | One indexed query that returns the last name and phone. |
| Unique email across all accounts | Unique constraint on the account email (module 006) | The interviewer record points to its login account, so one constraint covers every role. |
| Interviewer locked after start | Guarded `UPDATE ... WHERE interview_started_at IS NULL` when changing the interviewer | The lock holds even if a screen was left open from before the interview started. |
| Adding an interviewer creates an account | One database transaction for the interviewer and the account; invite email sent after commit (`transaction.on_commit`) | No interviewer without an account, and no invite email for a record that was rolled back. |
| Interviewers never deleted | No delete endpoint; `is_active` flag; `on_delete=PROTECT` on visit foreign keys | History keeps every interviewer a visit ever recorded. |

## Frontend choices

| Need | Choice | Reason |
|------|--------|--------|
| Check-in form | React Hook Form + Zod, rendered with shadcn/ui `Form` and `Input` | Instant field errors as TA types; the server still has the final say. |
| Pre-fill | TanStack Query request when the email field loses focus | Name and phone fill in without a page change, and stay editable. |
| Picking the interviewer | shadcn/ui `Combobox` listing active interviewers only | Searchable list; deactivated interviewers are never offered. |
| "Already on site" | Show the 409 message from the API next to the email field | The rule lives in the database; the UI just reports it. |
| Interviewer list | shadcn/ui `Table` with add/edit in a `Dialog`, and a deactivate/reactivate switch | No delete button exists, matching the rule. |

## Data notes

- `Candidate`: email (unique, stored lowercase).
- `Visit`: candidate FK, name and phone as entered, role, check-in time, check-in TA FK, interviewer FK, status, plus fields filled by modules 002 and 003.
- Index: `visit(candidate_id, checked_in_at DESC)` for pre-fill and candidate history.

## Not used, and why

- No cache: lookups are single-row queries on indexed columns.
- No global state library (Redux and similar): TanStack Query holds server data; form state lives in the form.

## Additional decisions (from planning)

| Need | Choice | Reason |
|------|--------|--------|
| Open-visit rule and interviewer lock need columns from later modules | The 001 migration creates `checked_out_at` and `interview_started_at` as nullable columns; only 003 and 002 write them | The partial unique index needs `checked_out_at` and the guarded interviewer update needs `interview_started_at`, so both must exist from the first migration. 002 and 003 add only their remaining fields. |
| Interviewer endpoints must not touch other roles | Every interviewer query filters `role = interviewer`; other ids return 404 | TA members cannot use these endpoints to deactivate or rename a TA member or admin. |
| Resend an expired invite from the interviewer list | Call the module 006 endpoint `POST /api/accounts/{id}/resend-invite`; the list shows `has_password` to decide when to offer it | One invite mechanism for every role. |
