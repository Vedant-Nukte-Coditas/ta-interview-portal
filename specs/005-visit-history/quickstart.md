# Quickstart: Visit History & Records

Validation scenarios for this module. Endpoint details are in [contracts/api.md](./contracts/api.md); field and filter rules are in [data-model.md](./data-model.md).

## Prerequisites

- Modules 006 (Phase 1-2), 001, 002 and 003 implemented: accounts and sign-in, `Visit`/`Candidate` with their indexes, `Reminder`, and `checkout_visit`.
- PostgreSQL 16 running and configured in `backend/portal/settings.py`; `TIME_ZONE` set to the office time zone.
- Backend dependencies installed (`backend/pyproject.toml`), frontend dependencies installed (`frontend/package.json`).
- `SEED_PASSWORD` environment variable set to a test password (at least 8 characters, a letter and a number). The seed command uses it for the test accounts it creates; it is never written to the repository.

## Setup

```bash
cd backend
python manage.py migrate
python manage.py seed_history --years 5 --visits-per-month 400
python manage.py runserver
```

In a second terminal:

```bash
cd frontend
npm run dev
```

`seed_history` creates, if missing, a set of test accounts (`ta1@example.test` as TA member, `int1@example.test` to `int5@example.test` as interviewers, one of them deactivated) and about 24,000 visits spread over five years with all four outcomes, 0-2 extensions, reminder rows and some returning candidates. It prints the number of visits created and the email of one returning candidate.

## Automated checks (high-risk rules)

```bash
cd backend
pytest history/tests/test_interviewer_privacy.py history/tests/test_edit_rules.py -v
```

Expected: all tests pass. They cover:

- `GET /api/me/past-visits` returns only the signed-in interviewer's checked-out visits and no row contains `candidate_email` or `candidate_phone` (key absent, not just empty).
- An interviewer gets 403 on visit history, candidate history, interviewer history and PATCH.
- PATCH with any non-editable field returns 400 and leaves the visit unchanged; PATCH on a waiting or in-interview visit returns 409; PATCH with a deactivated or non-interviewer account as `interviewer_id` returns 400.

## Scenario 1: Browse and filter visit history (US1)

1. Sign in at `http://localhost:5173/login` as `ta1@example.test`.
2. Open **History**. Expected: 50 checked-out visits, newest check-in first, with candidate, role, interviewer, check-in, checkout, outcome and total interview time; a total count is shown.
3. Set a date range of one month and outcome "finished during an extension". Expected: only visits with check-in dates in that month (office time) and that outcome; the URL holds the filters, and reloading the page shows the same list.
4. Add an interviewer filter choosing the deactivated interviewer. Expected: the filter offers deactivated interviewers and returns their visits.
5. Enter a candidate text that matches nothing. Expected: "No visits found".
6. Open any row. Expected: every recorded field, including check-in TA member, checked-out-by (name with role, or "system"), extensions used and each reminder's send time and delivery status.

## Scenario 2: 3-second target with several years of data (SC-002)

With the five-year seed loaded and signed in (session cookie saved in `cookies.txt` after `GET /api/csrf` and `POST /api/auth/login`), and `FROM`/`TO` set to the first and last day of the seeded period (`YYYY-MM-DD`):

```bash
curl -s -o /dev/null -w "%{time_total}\n" -b cookies.txt "http://localhost:8000/api/visits/history"
curl -s -o /dev/null -w "%{time_total}\n" -b cookies.txt "http://localhost:8000/api/visits/history?from=$FROM&to=$TO&outcome=finished_within_limit&page=40"
curl -s -o /dev/null -w "%{time_total}\n" -b cookies.txt "http://localhost:8000/api/visits/history?candidate=smith&role=engineer&interviewer=2"
curl -s -o /dev/null -w "%{time_total}\n" -b cookies.txt "http://localhost:8000/api/interviewers/2/visits?from=$FROM&to=$TO"
```

Expected: each `time_total` is well under 3 seconds. In the browser, applying a filter on the History page shows results in under 3 seconds (DevTools Network panel).

Optional plan check in `python manage.py dbshell`: `EXPLAIN ANALYZE` the SQL logged for a date-range query. Expected: it uses the `checked_in_at` index (or the `interviewer, checked_in_at` index when filtering by interviewer) and runs in milliseconds.

## Scenario 3: Candidate history (US2)

1. Use the returning-candidate email printed by the seed command, or check in the same email on two days through module 001 and check both visits out.
2. From any history row, open the candidate. Expected: `/history/candidates/<email>` lists every visit of that email, newest first, including an open visit if there is one.
3. `GET /api/candidates/nobody@example.test/visits` returns 404.

## Scenario 4: Interviewer history (US3)

1. Open **Interviewer history**, pick an interviewer and one day. Expected: only visits that interviewer started on that check-in date.
2. Create a visit with that interviewer assigned at check-in, then check it out while waiting (outcome `left_before_interview`). Expected: it appears in visit history and candidate history but not in interviewer history.

## Scenario 5: Interviewer's own past candidates (US3a)

1. Sign in as `int1@example.test`. Expected: the nav shows **My past candidates** and no History entries.
2. Open it. Expected: only checked-out visits whose interview this interviewer took (a visit assigned to them that ended `left_before_interview` is absent), newest first, showing name, role, check-in, start and checkout times, extensions used, outcome and total time; no email or phone on screen or in the `/api/me/past-visits` response (DevTools Network panel).
3. Navigate to `/history` directly. Expected: the page is refused (role guard) and `GET /api/visits/history` returns 403.

## Scenario 6: Edit a closed visit (US4)

1. As `ta1@example.test`, open a checked-out visit and choose **Edit**. Expected: the dialog shows only name, phone, role and interviewer; the interviewer picker lists active interviewers only.
2. Fix the name and save. Expected: the new name shows in visit history, candidate history and interviewer history; other visits of the same candidate keep their own name.
3. Send `PATCH /api/visits/<id>` with `{"outcome": "left_before_interview"}` or `{"candidate_email": "x@example.test"}`. Expected: 400, visit unchanged.
4. Send `PATCH /api/visits/<id>` for a waiting visit. Expected: 409.
5. Check the database: there is no table or column recording who edited the visit or when.
