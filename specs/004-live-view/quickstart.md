# Quickstart: Live View Validation

These scenarios check the user stories in [spec.md](./spec.md) against a running portal. Endpoint and field details are in [contracts/api.md](./contracts/api.md) and [data-model.md](./data-model.md).

## Prerequisites

- Modules 006 (setup, auth, roles), 001 (check-in, interviewer list), 002 (start interview, worker) and 003 (checkout, mark finished) are implemented.
- PostgreSQL is running and migrations are applied:

  ```bash
  cd backend
  python manage.py migrate
  python manage.py create_admin
  ```

- Three processes are running, each in its own terminal:

  ```bash
  cd backend && python manage.py runserver
  cd backend && python manage.py run_timer_worker
  cd frontend && npm run dev
  ```

- Accounts: one admin (from `create_admin`), one TA member (added by the admin on the TA members page), and two interviewers, A and B (added on the interviewer list, passwords set through their invite links).
- Two browsers or one normal and one private window, so two users can be signed in at once.

## Automated checks

```bash
cd backend && pytest live_view
cd frontend && npx vitest run src/features/live-view
```

Expected: all tests pass. They cover:

- `backend/live_view/tests/test_interviewer_view.py`: an interviewer gets only their own open visits, and the response has no `candidate_email`, `candidate_phone` or `checked_in_by` keys and does not contain the candidate's email or phone anywhere in the body; a TA member gets all open visits with email and phone.
- `backend/live_view/tests/test_background_poll.py`: a request with `X-Background-Poll: 1` leaves the session `last_activity` unchanged; a request without it updates it; a session whose `last_activity` is more than 2 hours old gets 401 on a poll.
- `frontend/src/features/live-view/api.test.ts`: the live view query sends `X-Background-Poll: 1` and refetches every 3000 ms.

## Scenario 1: Who is on site (User Story 1)

1. Sign in as the TA member in window 1 and open `/live-view`. Both "Waiting" and "In interview" show as empty.
2. Sign in as the admin in window 2 and open `/live-view`.
3. In window 2, check in candidate C1 with interviewer A, and candidate C2 with no interviewer.
4. Watch window 1 without reloading. **Expected**: within 5 seconds both appear under "Waiting"; C2 shows that no interviewer is recorded.
5. In window 1, use the row actions: record interviewer B on C2, then start C1's interview. **Expected**: C2 shows interviewer B; C1 moves to "In interview" at once in window 1 and within 5 seconds in window 2.
6. In window 2, check out C2. **Expected**: C2 leaves the live view in both windows within 5 seconds.
7. Type part of C1's name, email or phone into the search box. **Expected**: only C1 remains listed; clearing the box shows all entries again.

## Scenario 2: Time remaining and extensions (User Story 2)

1. With C1 in interview, look at its row. **Expected**: name, role, interviewer, start time, extensions used 0, and time remaining about 2:00:00, counting down every second.
2. Move C1's limit close to now from the Django shell, so the worker reaches it quickly:

   ```bash
   cd backend
   python manage.py shell -c "from datetime import timedelta; from django.utils import timezone; from visits.models import Visit; Visit.objects.filter(candidate__email='<C1 email>', checked_out_at__isnull=True).update(limit_at=timezone.now() + timedelta(seconds=30))"
   ```

3. Watch the row. **Expected**: within 5 seconds of the update the time remaining shows about 0:00:30. When it reaches zero the row shows "Over limit" for up to about 15 seconds (worker interval); then extensions used shows 1 and time remaining resets to about 0:15:00, without reloading.
4. Make the next reminder fail: stop the SMTP server or set an unreachable `EMAIL_HOST` and restart the worker, then repeat step 2. **Expected**: after the second extension, extensions used shows 2 and the row shows "reminder not delivered".
5. Check C1 out. **Expected**: the row, with its "reminder not delivered" flag, leaves the live view.
6. Compare the time remaining shown with `limit_at - now` computed in the Django shell. **Expected**: they differ by less than 1 minute (SC-002), even if the browser machine's clock is set a few minutes wrong.

## Scenario 3: Interviewer sees only their own candidates (User Story 3)

1. As the TA member, check in C3 and C4 with interviewer A and C5 with interviewer B; start C3's interview.
2. Sign in as interviewer A in window 2 and open `/my-candidates`. **Expected**: C4 under waiting and C3 under in interview with time remaining and extensions used; C5 is not listed.
3. Open the browser developer tools, Network tab, and select a `live-view` request. **Expected**: the request has header `X-Background-Poll: 1`; the response body contains no `candidate_email`, no `candidate_phone`, and none of C3's or C4's email or phone values.
4. As interviewer A, click "Mark finished" on C3. **Expected**: C3 leaves A's view at once and leaves the TA live view within 5 seconds; the visit is closed as checked out by interviewer A (module 003).
5. As interviewer A, open `/live-view` directly by URL. **Expected**: the full live view is not shown; the user is sent to `/my-candidates`.

## Scenario 4: Polling does not keep a user signed in

1. As the TA member, leave `/live-view` open and do nothing else.
2. From the Django shell, set that session's `last_activity` to more than 2 hours ago (or wait 2 hours).
3. **Expected**: the next poll gets 401 and the browser goes to the login page. Polls alone never extend the session.
