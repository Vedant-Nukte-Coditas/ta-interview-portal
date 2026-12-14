# Research: Visit History & Records

Portal stack: Django + Django Ninja (JSON API), PostgreSQL and one background worker on the backend; React + TypeScript (Vite), Tailwind CSS + shadcn/ui, TanStack Query, React Router and React Hook Form + Zod on the frontend.


## What this module needs

- Visit history filtered by check-in date range, candidate, interviewer, role and outcome.
- Candidate history (newest first) and interviewer history.
- Filtered results in under 3 seconds with several years of records (SC-002).
- Records kept forever; after checkout, only name, phone, role and interviewer can be edited.
- Interviewers see only their own past visits, without email or phone (FR-012). No export.

## Backend choices

| Need | Choice | Reason |
|------|--------|--------|
| Storage forever | PostgreSQL | A few hundred visits a month is tens of thousands of rows over years. PostgreSQL handles that easily on a small server. |
| Fast filters | Indexes on `visit(checked_in_at)`, `visit(candidate_id, checked_in_at DESC)`, `visit(interviewer_id, checked_in_at)`, `visit(outcome)` | Each filter uses an index, so results stay well under 3 seconds as history grows. |
| Paging | Server-side paging, 50 rows a page | Responses stay small however many visits match. |
| Edits after checkout | `PATCH` endpoint whose schema accepts only name, phone, role and interviewer | Fields that must not change are rejected by the server, whatever the frontend sends. |
| Records never removed | No delete endpoint; `on_delete=PROTECT` on visit foreign keys | Deleting a candidate or interviewer cannot remove their visits. |
| Interviewer history | Same queries filtered by the signed-in interviewer, with a schema without email or phone | Same approach as the live view, so the rule is enforced one way. |

## Frontend choices

| Need | Choice | Reason |
|------|--------|--------|
| Filters | Kept in the URL with React Router search params; date range with the shadcn/ui `Calendar` date-range picker | A filtered list can be bookmarked, shared or refreshed. |
| Results table | shadcn/ui data table (TanStack Table) with server-side paging | Sorting and paging that stay fast with years of records. |
| Data loading | TanStack Query keyed by the filter values | Going back to an earlier filter shows cached results at once. |
| Editing a closed visit | shadcn/ui `Dialog` with a React Hook Form + Zod form holding only the four editable fields | The form matches the rule; the server enforces it too. |
| Candidate history | A page per candidate email, newest first | Matches the spec's candidate history. |

## Planning decisions

| Need | Choice | Reason |
|------|--------|--------|
| Which visits each view lists | Visit history: checked-out visits only. Candidate history: all visits, including an open one. Interviewer history and the interviewer's own past visits: visits with an interview start time (the own list also needs a checkout) | Matches "past visits" and "all visits of one candidate". A start time is what "took the interview" means, and it leaves out `left_before_interview` without a separate rule. |
| Visit detail (every recorded field, reminder times) | Each TA history row carries every field and its reminders; the detail dialog opens from the row | The shared API has no single-visit GET. Prefetching reminders for 50 rows is one extra query. |
| Candidate and role filters | Case-insensitive substring match (candidate on email or name) with no extra index | A sequential scan over tens of thousands of rows takes milliseconds. A `pg_trgm` GIN index is the upgrade if measurement shows a slowdown. |
| Date filter | Office-time dates converted to a UTC half-open range on `checked_in_at` | Uses the `checked_in_at` index; filtering on a computed local date would not. |
| Edit validation | Ninja schema with `extra="forbid"`; `interviewer_id` must be an active interviewer and cannot be null; guarded `UPDATE ... WHERE checked_out_at IS NOT NULL` | Forbidden fields fail with 400 instead of being ignored silently; the closed-visit check and the update happen in one statement. |
| Checking the 3-second target | `seed_history` management command that bulk-inserts several years of synthetic visits | The target can only be checked with realistic volume; a command is repeatable on any machine. |

## Not used, and why

- No search engine (Elasticsearch and similar): indexed PostgreSQL queries meet the 3-second target at this size.
- No edit log: the requirements say edits are not logged.
- No export button or CSV endpoint: the requirements rule it out.
