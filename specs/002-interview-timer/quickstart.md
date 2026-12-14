# Quickstart: Interview Timer & Extensions

Validation scenarios for the three user stories. Commands run from `backend/` unless noted.

## Prerequisites

- Module 006 setup done: PostgreSQL running, migrations applied (`python manage.py migrate`), an admin created with `python manage.py create_admin`, and a TA member account.
- Module 001 done: at least one active interviewer, and a way to check a candidate in.
- Module 003 done: `checkout_visit` available (needed for User Story 3).
- Email for local runs: Django's console email backend (`django.core.mail.backends.console.EmailBackend`) so reminder emails print in the worker's terminal. For the failure scenario, point the SMTP settings at a closed port (for example host `127.0.0.1`, port `1`).
- `DEFAULT_FROM_EMAIL` and `TIME_ZONE` set.

## Automated tests

```bash
pytest interview_timer/tests
```

Expected: all tests pass.

## Signing in for API calls

```bash
curl -c jar -b jar http://localhost:8000/api/csrf
# read the csrftoken value from the jar file into $CSRF
curl -c jar -b jar -H "X-CSRFToken: $CSRF" -H "Content-Type: application/json" \
  -d '{"email":"ta@example.com","password":"<password>"}' http://localhost:8000/api/auth/login
```

After login, read the new `csrftoken` from the jar again. Check in a candidate through module 001 (UI or `POST /api/visits`) with a real inbox you can read, note the visit id as `$VISIT`.

## User Story 1: Start the interview timer

1. Waiting visit without an interviewer:

   ```bash
   curl -b jar -H "X-CSRFToken: $CSRF" -X POST http://localhost:8000/api/visits/$VISIT/start
   ```

   Expected: `409`, `Record an interviewer before starting the interview.`

2. Record an interviewer (`PATCH /api/visits/$VISIT/interviewer`), then repeat the call.
   Expected: `200` with `interview_started_at`, `limit_at` exactly 2 hours later, `extensions_used: 0`. The live view shows the visit under "in interview".

3. Repeat the call.
   Expected: `409`, `The interview has already started.`; `interview_started_at` unchanged.

4. Sign in as an interviewer and call start on any visit.
   Expected: `403`.

5. UI: on the live view, the start button on a waiting row is disabled until an interviewer is recorded; clicking it moves the row to "in interview".

## User Story 2: Reminder and extension

The worker acts on `limit_at`, so move the limit into the past instead of waiting 2 hours.

1. Put the started visit's limit in the past:

   ```bash
   python manage.py shell -c "from django.utils import timezone as t; from datetime import timedelta as d; from visits.models import Visit; Visit.objects.filter(pk=$VISIT).update(interview_started_at=t.now()-d(hours=2, seconds=5), limit_at=t.now()-d(seconds=5))"
   python manage.py run_timer_worker --once
   ```

   Expected: one reminder email printed (subject `Your interview time has been extended`, body ends `Extension 1 of 2.`, from `DEFAULT_FROM_EMAIL`, to the candidate). In the database: `extensions_used = 1`, `limit_at = interview_started_at + 2h15m`, one `Reminder` with `number = 1`, `status = sent`.

2. Shift both times back by another 15 minutes and run the worker again:

   ```bash
   python manage.py shell -c "from datetime import timedelta as d; from django.db.models import F; from visits.models import Visit; Visit.objects.filter(pk=$VISIT).update(interview_started_at=F('interview_started_at')-d(minutes=15), limit_at=F('limit_at')-d(minutes=15))"
   python manage.py run_timer_worker --once
   ```

   Expected: second email `Extension 2 of 2.`; `extensions_used = 2`; `limit_at = interview_started_at + 2h30m`; `Reminder` 2 `sent`.

3. Checked out before the limit: start a new visit, check it out through module 003, set its `limit_at` in the past, run `run_timer_worker --once`.
   Expected: no email, `extensions_used` stays 0, no `Reminder` row.

4. Failed email: switch to the SMTP backend pointed at the closed port, start a new visit, set its limit in the past as in step 1, run `run_timer_worker --once`.
   Expected: worker logs the send failure and keeps running; `extensions_used = 1`; `Reminder` 1 has `status = failed`; the live view shows "reminder not delivered" on the visit until it is checked out.

## User Story 3: Automatic checkout

1. Take the visit from User Story 2 (2 extensions), shift both times back another 15 minutes, run `run_timer_worker --once`.
   Expected: no third email; visit checked out with `checked_out_by_system = true`, `checked_out_by` empty, `checked_out_at = limit_at = interview_started_at + 2h30m`, outcome `auto_checkout_after_second_extension`, `total_interview_time = 2:30:00`. The visit leaves the live view.

2. Catch-up after an outage: start a new visit, then set `interview_started_at` to 3 hours ago and `limit_at` to `interview_started_at + 2h`. Run `run_timer_worker --once`.
   Expected, in one pass: extension 1 and extension 2 applied with no emails sent (both reminders recorded as `failed`, not delivered), then automatic checkout with `checked_out_at = interview_started_at + 2h30m` (not the current time) and total time 2h30m.

## Continuous run

```bash
python manage.py run_timer_worker
```

Start a visit with `limit_at` set 1 minute ahead. Expected: within 15 seconds after the limit passes, the reminder is sent and the extension applied. Sign everyone out; the worker carries on.
