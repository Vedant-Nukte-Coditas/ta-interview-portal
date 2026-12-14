# Contracts: Interview Timer & Extensions

All endpoints are JSON under `/api`, authenticated with the Django session cookie (Ninja `django_auth`). Unsafe methods need the `X-CSRFToken` header (cookie from `GET /api/csrf`). Error bodies use the Ninja default shape `{ "detail": "<message>" }`.

## POST /api/visits/{id}/start

Starts the interview timer on a waiting visit.

- **Role**: `ta` or `admin` (`require_role("ta", "admin")`).
- **Path**: `id` - visit id (integer).
- **Request body**: none.

**200 response**

| Field | Type | Notes |
|-------|------|-------|
| `id` | integer | Visit id |
| `interview_started_at` | string (ISO 8601, UTC) | Database time at start |
| `limit_at` | string (ISO 8601, UTC) | `interview_started_at + 2h` |
| `extensions_used` | integer | Always 0 |

**Errors**

| Status | When | `detail` |
|--------|------|----------|
| 401 | Not signed in, or session ended | Ninja default |
| 403 | Signed in as `interviewer` | `Not allowed for this role.` |
| 404 | No visit with this id | `Visit not found.` |
| 409 | No interviewer recorded | `Record an interviewer before starting the interview.` |
| 409 | Interview already started (original start time kept) | `The interview has already started.` |
| 409 | Visit checked out | `The visit is already checked out.` |

The start is one guarded `UPDATE ... WHERE id = :id AND interviewer_id IS NOT NULL AND interview_started_at IS NULL AND checked_out_at IS NULL`. The assigned interviewer's `is_active` is not checked: an interviewer deactivated after assignment can still take the interview. If no row changes, the visit is re-read to pick the 404 or 409 reason. Two simultaneous starts: the first wins, the second gets 409.

## Worker: `python manage.py run_timer_worker`

Behaviour contract (backend only; no HTTP).

- Runs forever, one pass every 15 seconds. Option `--once` runs a single pass and exits (used by tests and manual validation).
- A pass repeats the step below until no due visit is left, then sleeps.
- **Step** (one transaction):
  1. Select one visit with `checked_out_at IS NULL AND interview_started_at IS NOT NULL AND limit_at <= now()`, ordered by `limit_at`, `FOR UPDATE SKIP LOCKED`.
  2. If `extensions_used` is 0 or 1 (= n): `UPDATE visit SET extensions_used = n + 1, limit_at = limit_at + 15 minutes WHERE id = :id AND checked_out_at IS NULL AND extensions_used = n`. If 1 row changed, insert `Reminder(visit, number = n + 1, attempted_at = now(), status = 'failed')`. If 0 rows changed, do nothing.
  3. If `extensions_used` is 2: call `checkout_visit(visit.id, by_system=True)`.
  4. Commit. Then, if a reminder was created and the step ran within 1 minute of the limit it crossed (the `limit_at` before the update), send the reminder email; on success set that `Reminder.status = 'sent'`. A later step sends no email and leaves the reminder `failed`.
- **Catch-up after an outage**: because `limit_at` advances from the previous limit, a visit that is still due after one step is picked again in the same pass. Every missed step runs in order: extension 1, extension 2, then automatic checkout with checkout time = `limit_at` (start + 2h30m). Reminder emails for steps more than 1 minute late are not sent; their `Reminder` rows stay `failed` (not delivered) with the real processing time as `attempted_at`, so the live view flags the visit while it is open.
- **Already checked out**: a visit closed by a person is never selected; if it is closed between selection and the guarded update, the update changes no rows and nothing is sent.
- **Email failure**: any exception from sending (including the `EMAIL_TIMEOUT` timeout) is logged and leaves the reminder `failed`. The extension stays applied. No retry.
- **Errors in a step**: logged; the transaction rolls back and the worker continues with the next pass.
- **Several workers by mistake**: `SKIP LOCKED` and the guarded update mean each step happens once.

## Dependency on module 003: `checkout_visit`

`checkout_visit(visit_id, by_account=None, by_system=False)` in `backend/checkout/services.py`.

Expected by this module when `by_system=True`:

- Sets `checked_out_at = limit_at` (the limit time, not the time the worker ran), `checked_out_by_system = true`, `checked_out_by = null`, `outcome = 'auto_checkout_after_second_extension'`, `total_interview_time = checked_out_at - interview_started_at` (2h30m).
- Uses the guarded `UPDATE ... WHERE checked_out_at IS NULL`; if a person checked out first, it changes nothing and the worker treats that as done (no error, no email).

## Reminder email

- **Function**: `send_reminder(visit, number) -> bool` in `backend/interview_timer/emails.py`. Returns `True` when the SMTP server accepted the message, `False` on any failure.
- **Transport**: Django `send_mail` over SMTP, `fail_silently=False`.
- **From**: `settings.DEFAULT_FROM_EMAIL` (TA team address).
- **To**: the candidate's email (`visit.candidate.email`). One recipient.
- **Subject**: `Your interview time has been extended`
- **Body** (template `backend/templates/emails/reminder.txt`):

```text
Hi {{ candidate_name }}, your interview for {{ role }} has gone past the permitted time. We have extended it by 15 minutes. Extension {{ number }} of 2.
```

  `candidate_name` and `role` come from the visit (`visit.candidate_name`, `visit.role`); `number` is 1 or 2.
- Plain text only; no HTML part.
