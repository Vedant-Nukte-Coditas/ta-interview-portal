# Quickstart: Visit Check-in

These scenarios check that module 001 works end to end. Endpoint details are in [contracts/api.md](./contracts/api.md) and the tables in [data-model.md](./data-model.md).

## Prerequisites

- Module 006 Phase 1-2 is complete: the backend and frontend run, login works, and a TA member account with a password exists. Use a test account from your local setup and do not use real staff credentials.
- PostgreSQL 16 is running and `backend/portal/settings.py` points at it.
- Outgoing email in development is captured rather than delivered, for example with `EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"`, so invite emails appear in the runserver console.

```bash
cd backend
python manage.py migrate
python manage.py runserver            # http://localhost:8000

cd frontend
npm run dev                           # http://localhost:5173, proxies /api to :8000
```

## Automated check: open-visit uniqueness

```bash
cd backend
pytest visits/tests/test_open_visit_uniqueness.py -v
```

Expected: all tests pass. In particular:
- A second check-in for the same email (any letter case) while the first visit is open returns 409, and only one open visit exists.
- Two check-ins for the same email sent at the same moment produce one 201 and one 409.
- After the open visit gets a `checked_out_at`, a new check-in for that email succeeds and creates a second visit linked to the same candidate.

## API session for the manual scenarios

```bash
API=http://localhost:8000/api
JAR=$(mktemp)
curl -s -c $JAR $API/csrf > /dev/null
CSRF=$(grep csrftoken $JAR | awk '{print $7}')
H=(-b $JAR -c $JAR -H "X-CSRFToken: $CSRF" -H "Content-Type: application/json")
curl -s "${H[@]}" -X POST $API/auth/login -d "{\"email\":\"$TA_EMAIL\",\"password\":\"$TA_PASSWORD\"}"
CSRF=$(grep csrftoken $JAR | awk '{print $7}')   # token rotates on login
H=(-b $JAR -c $JAR -H "X-CSRFToken: $CSRF" -H "Content-Type: application/json")
```

`TA_EMAIL` and `TA_PASSWORD` are environment variables holding the local test TA account.

## Scenario 1: Check in an arriving candidate (US1)

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/visits \
  -d '{"email":"Asha.Rao@example.com","name":"Asha Rao","phone":"+91 90000 00001","role":"Backend Engineer"}'
```

Expected: `201`. `status` is `waiting`, `candidate_email` is `asha.rao@example.com`, `checked_in_at` is the current time, `checked_in_by` is the TA account, and `interviewer` is null.

Validation (expected `400` with one entry per failing field):

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/visits -d '{"email":"","name":"","phone":"","role":""}'
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/visits \
  -d '{"email":"not-an-email","name":"A","phone":"1","role":"R"}'
```

Already on site (expected `409`, "This candidate is already on site."):

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/visits \
  -d '{"email":"asha.rao@example.com","name":"Asha Rao","phone":"+91 90000 00001","role":"Backend Engineer"}'
```

Pre-fill:

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" $API/candidates/asha.rao%40example.com/last-visit   # 200 {name, phone}
curl -s -w '\n%{http_code}\n' "${H[@]}" $API/candidates/new.person%40example.com/last-visit  # 404
```

In the browser at `/check-in`: type a known email and leave the field. Name and phone fill in and can be edited. Leave a required field empty and submit: the field shows an error. Check in a candidate who is on site: the "already on site" message appears under the email field.

## Scenario 2: Maintain the interviewer list (US3)

Run this before Scenario 3 so an interviewer exists.

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/interviewers -d '{"name":"Ravi Iyer","email":"ravi.iyer@example.com"}'
```

Expected: `201` with `is_active` true and `has_password` false. The runserver console shows an invite email to `ravi.iyer@example.com`. Note the returned `id` as `$IV`.

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/interviewers -d "{\"name\":\"Dup\",\"email\":\"$TA_EMAIL\"}"   # 409 email in use
curl -s -w '\n%{http_code}\n' "${H[@]}" -X PATCH $API/interviewers/$IV -d '{"name":"Ravi K. Iyer"}'          # 200, new name
curl -s -w '\n%{http_code}\n' "${H[@]}" -X PATCH $API/interviewers/$IV -d '{"email":"ravi.k@example.com"}'    # 200; new invite to ravi.k@example.com
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/interviewers/$IV/deactivate                              # 200, is_active false
curl -s "${H[@]}" "$API/interviewers?active=true"                                                              # Ravi not listed
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/interviewers/$IV/reactivate                              # 200, is_active true
curl -s -w '\n%{http_code}\n' "${H[@]}" -X DELETE $API/interviewers/$IV                                       # 405, no delete
```

Role guard: call `POST /api/interviewers/<TA member account id>/deactivate`. Expected `404`, because the endpoint only matches interviewers.

Login effect (with module 006): sign in as the interviewer after setting a password from the invite link, deactivate them from a TA session, then make any request from the interviewer session. Expected `401`. After reactivation the interviewer can sign in again.

In the browser at `/interviewers`: the table lists interviewers with an active switch, an edit action, and "resend invite" for interviewers without a password. There is no delete action.

## Scenario 3: Record the interviewer (US2)

Use the visit id from Scenario 1 as `$V` and the interviewer id as `$IV`. Add a second interviewer and note its id as `$IV2`.

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X PATCH $API/visits/$V/interviewer -d "{\"interviewer_id\":$IV}"   # 200, interviewer = Ravi
curl -s -w '\n%{http_code}\n' "${H[@]}" -X PATCH $API/visits/$V/interviewer -d "{\"interviewer_id\":$IV2}"  # 200, replaced; still one interviewer
```

Deactivated interviewer cannot be picked: deactivate `$IV`, then `PATCH` with it. Expected `400`. Reactivate afterwards.

Lock after start (needs module 002):

```bash
curl -s -w '\n%{http_code}\n' "${H[@]}" -X POST $API/visits/$V/start                                        # 200 (002)
curl -s -w '\n%{http_code}\n' "${H[@]}" -X PATCH $API/visits/$V/interviewer -d "{\"interviewer_id\":$IV}"   # 409
```

Without module 002, simulate the start in `python manage.py shell` by setting `interview_started_at` on the visit, then repeat the `PATCH`. Expected `409`.

Start without interviewer (needs module 002): check in a new candidate and call `POST /api/visits/{id}/start` without recording an interviewer. Expected `409`. Setting `interview_started_at` on a visit with no interviewer directly in the database fails with the `visit_started_needs_interviewer` CHECK.

## Scenario 4: Returning candidate (edge case)

Once module 003 can check the Scenario 1 visit out (or `checked_out_at` is set in the shell), check in `asha.rao@example.com` again with a different phone. Expected `201`: a new visit for the same candidate. The earlier visit still shows the old phone. `last-visit` returns the new phone.

## Role check

Sign in as an interviewer and call any endpoint above. Expected `403`.
