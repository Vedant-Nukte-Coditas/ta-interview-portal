# Research: Interview Timer & Extensions

Portal stack: Django + Django Ninja (JSON API), PostgreSQL and one background worker on the backend; React + TypeScript (Vite), Tailwind CSS + shadcn/ui, TanStack Query, React Router and React Hook Form + Zod on the frontend.


## What this module needs

- A 2-hour limit from interview start, extended by 15 minutes up to twice (FR-005).
- Reminder emails sent within 1 minute of a limit being reached (SC-001).
- A failed email must not stop the extension, and must be flagged (FR-012).
- Everything runs with nobody signed in, and survives restarts (FR-010).
- If a person checks the candidate out at the same moment as a limit, whoever is recorded first wins.

## Backend choices

| Need | Choice | Reason |
|------|--------|--------|
| Starting the interview | `POST /api/visits/{id}/start`, refused unless an interviewer is recorded | The rule that an interviewer must be set first is checked on the server. |
| Timers | A `limit_at` timestamp on the visit, stored in PostgreSQL | The timer is a row in the database, not something held in memory. A restart or deploy loses nothing; the worker picks up overdue visits when it comes back. |
| Acting on timers | One worker process (a Django management command, `run_timer_worker`) that checks every 15 seconds for visits still in interview with `limit_at <= now()` | Meets the 1-minute target with room to spare. One process, no extra infrastructure. |
| No double processing | `SELECT ... FOR UPDATE SKIP LOCKED` on due visits, inside a transaction | Each due visit is handled once, even if a second worker is ever started by mistake. |
| First recorded wins | The extension is applied with `UPDATE ... WHERE checked_out_at IS NULL AND extensions_used = <n>` | If a TA member or interviewer checked the visit out first, the update changes no rows and nothing is sent. |
| Reminder email | Django `send_mail` over the TA team's SMTP account, sent after the extension is committed | The extension is saved first, so a failed or slow email cannot block it. The attempt time and sent/failed status are saved as a `Reminder` row. |
| Automatic checkout | The worker calls module 003's checkout function with "system" as who checked out | One checkout path for people and the system. |
| Clock | Database time (`now()`), stored in UTC, shown in the office time zone | One clock for everything; users' devices are never trusted for times. |

## Frontend choices

| Need | Choice | Reason |
|------|--------|--------|
| Start interview | A button on the waiting row, disabled until an interviewer is picked; sends the start request with a TanStack Query mutation | Clear feedback in the UI; the server enforces the same rule. |
| Showing extensions | shadcn/ui `Badge` for "extension 1 of 2" and a warning badge for "reminder not delivered" | Readable at a glance in the live view. |
| Timer logic | None in the browser beyond displaying the countdown | The browser never decides when an extension or checkout happens. Closing every tab changes nothing. |

## Data notes

- `Visit`: `interview_started_at`, `limit_at`, `extensions_used` (0 to 2).
- `Reminder`: visit FK, number (1 or 2), attempted_at, status (sent or failed).
- Index: partial index on `visit(limit_at) WHERE checked_out_at IS NULL AND interview_started_at IS NOT NULL`, so the worker's check stays fast as history grows.

## Not used, and why

- No Celery or Redis: a single polling loop meets the 1-minute target for one office. Add them if background work grows beyond what one loop handles.
- No in-process timers (threads, `sleep` per visit): they are lost on restart.
- No retry of failed reminders: the requirements flag them for the TA team instead.

## Worker details

| Need | Choice | Reason |
|------|--------|--------|
| Missed steps after an outage | Each extension adds 15 minutes to the previous `limit_at`, not to the current time; the worker handles one due visit per transaction and repeats until none is due | A visit that missed several limits is picked again in the same pass, so every step runs in order and the visit ends in the state it would have reached. Automatic checkout uses `limit_at` as the checkout time. |
| Reminders missed during an outage | Not sent when the step runs more than 1 minute after the limit it crossed; the extension still applies and the reminder is recorded as `failed` (not delivered) | An email saying "your interview has been extended" that arrives long after the fact misleads the candidate. Recording it as not delivered reuses the existing live view flag, so TA tells the candidate in person. 1 minute matches the SC-001 delivery target. |
| Crash between extension and email | The `Reminder` row is inserted as `failed` in the extension transaction and updated to `sent` after the SMTP server accepts the email | A crash leaves the reminder flagged "reminder not delivered" instead of silently missing. |
| Slow SMTP server | `EMAIL_TIMEOUT = 10` seconds | A hung connection cannot stall the loop past the 1-minute target. |
| Testing without waiting 2 hours | `run_timer_worker --once` runs one pass and exits | Tests and manual checks set `limit_at` in the past and run one pass. |
