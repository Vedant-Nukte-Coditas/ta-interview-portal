# Quickstart: Visit Checkout & Outcome

Validation scenarios for the user stories in [spec.md](./spec.md). Endpoint details are in [contracts/api.md](./contracts/api.md); outcome rules are in [data-model.md](./data-model.md).

## Prerequisites

- Modules 006 (project setup, login, roles), 001 (check-in, `Visit`) and 002 (start interview, timer fields, `run_timer_worker`) are implemented and migrated.
- PostgreSQL 16 running; backend settings point at it.
- Test accounts from the 006 setup: one TA member, two interviewers (A and B). Passwords are in environment variables `TA_PASSWORD`, `INT_A_PASSWORD`, `INT_B_PASSWORD`; emails in `TA_EMAIL`, `INT_A_EMAIL`, `INT_B_EMAIL`.

```bash
cd backend
python manage.py migrate
python manage.py runserver            # http://localhost:8000
python manage.py run_timer_worker     # second terminal, needed for scenario 2 only
cd ../frontend && npm run dev         # third terminal, http://localhost:5173
```

## Automated checks

```bash
cd backend
pytest checkout
```

Expected: all tests pass (constraints, outcome rules, checkout race, system checkout, left before interview, finish endpoint permissions and no email/phone in responses).

## Signing in from the command line

```bash
login() {  # $1 = cookie jar, $2 = email, $3 = password
  curl -s -c "$1" -b "$1" http://localhost:8000/api/csrf > /dev/null
  CSRF=$(awk '/csrftoken/ {print $7}' "$1")
  curl -s -c "$1" -b "$1" -H "X-CSRFToken: $CSRF" -H "Content-Type: application/json" \
       -d "{\"email\":\"$2\",\"password\":\"$3\"}" http://localhost:8000/api/auth/login
}
post() {   # $1 = cookie jar, $2 = path
  CSRF=$(awk '/csrftoken/ {print $7}' "$1")
  curl -s -w '\nHTTP %{http_code}\n' -b "$1" -c "$1" -H "X-CSRFToken: $CSRF" -X POST "http://localhost:8000$2"
}
login ta.jar "$TA_EMAIL" "$TA_PASSWORD"
login a.jar  "$INT_A_EMAIL" "$INT_A_PASSWORD"
login b.jar  "$INT_B_EMAIL" "$INT_B_PASSWORD"
```

Create visits through the UI or `POST /api/visits` and `POST /api/visits/{id}/start` (modules 001 and 002). Where a scenario needs a visit in a given timer state, set it in `python manage.py shell` by updating `interview_started_at`, `limit_at` and `extensions_used` on that visit only.

## Scenario 1: TA checks out a finished candidate (US1)

1. Check in a candidate with interviewer A and start the interview. Note the visit id `$V`.
2. `post ta.jar /api/visits/$V/checkout`
   - Expected: HTTP 200; `outcome` = `finished_within_limit`; `checked_out_by.name` = the TA member; `checked_out_by_system` = false; `total_interview_time` ≈ time since start.
3. Repeat step 2.
   - Expected: HTTP 409, `"This visit is already checked out."`; the visit is unchanged.
4. On a new in-interview visit set `interview_started_at` = now - 2h - 10 s and leave `extensions_used = 0` (worker stopped), then check out.
   - Expected: `outcome` = `finished_during_extension` (elapsed time decides, not the extension count). With `interview_started_at` = now - 1h59m the outcome is `finished_within_limit`.
5. In the browser as the TA member: on the live view, click the checkout button on an in-interview row, confirm in the dialog.
   - Expected: the row disappears at once; the whole action takes under 15 seconds (SC-001).
6. Open the live view in two browser tabs, open the checkout dialog for the same visit in both, confirm in the first, then in the second.
   - Expected: the second shows a toast saying the visit is already checked out.

## Scenario 2: System checks out after the second extension (US2)

1. Start an interview; in the shell set `interview_started_at` = now - 2h30m - 2 min, `extensions_used = 2`, `limit_at = interview_started_at + 2h30m`.
2. Wait up to 15 seconds with `run_timer_worker` running.
   - Expected: the visit is closed with `checked_out_by_system` = true, `checked_out_by` = null, `outcome` = `auto_checkout_after_second_extension`, `checked_out_at` = `limit_at` (not the time the worker ran), `total_interview_time` = 2h30m. No third reminder email is sent.
3. `post ta.jar /api/visits/$V/checkout`
   - Expected: HTTP 409.

## Scenario 3: Interviewer marks their interview finished (US2a)

1. Check in a candidate with interviewer A and start the interview (`$V`).
2. `post b.jar /api/visits/$V/finish`
   - Expected: HTTP 403; visit still open.
3. `post ta.jar /api/visits/$V/finish`
   - Expected: HTTP 403 (TA members use `/checkout`).
4. `post a.jar /api/visits/$V/finish`
   - Expected: HTTP 200; `checked_out_by.name` = interviewer A; outcome by elapsed time; the body has no candidate email or phone.
5. Repeat step 4.
   - Expected: HTTP 409; visit unchanged.
6. Check in another candidate with interviewer A but do not start the interview (`$W`). `post a.jar /api/visits/$W/finish`
   - Expected: HTTP 403; visit still waiting.
7. In the browser as interviewer A: the live view shows "Mark finished" on in-interview rows only, not on waiting rows.

## Scenario 4: TA checks out a candidate who left before the interview (US3)

1. Check in a candidate, do not start the interview (`$W`).
2. `post ta.jar /api/visits/$W/checkout`
   - Expected: HTTP 200; `outcome` = `left_before_interview`; `total_interview_time` = null; `interview_started_at` stays null; the candidate leaves the live view's waiting list.
3. Check the same candidate in again.
   - Expected: accepted (no open visit remains).

## Scenario 5: Simultaneous checkout (edge case)

Covered by `pytest checkout/tests/test_checkout_race.py`: two concurrent checkouts of one visit (TA + interviewer, or TA + system) produce exactly one closed visit; the other caller gets 409 or `AlreadyCheckedOut`.
