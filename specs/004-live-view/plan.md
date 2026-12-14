# Implementation Plan: Live View

**Branch**: `004-live-view` | **Spec**: [spec.md](./spec.md)

## Summary

The live view shows every open visit (checked in, not checked out), split into "waiting" and "in interview", with time remaining, extensions used and a "reminder not delivered" flag. TA members and admins see all open visits; a signed-in interviewer sees only the open visits that record them as interviewer, without candidate email or phone.

One read-only endpoint, `GET /api/live-view`, returns `server_now` and the two lists in one response. The response shape depends on the caller's role: interviewers get a separate Ninja schema that has no email or phone fields. The frontend polls the endpoint every 3 seconds with TanStack Query (`refetchInterval: 3000`) and sends `X-Background-Poll: 1`, so polling does not count as user activity for the 2-hour idle logout (module 006). Time remaining counts down every second in the browser from `limit_at`, corrected by `server_now` on each refresh. The module owns no tables and no migrations. See [research.md](./research.md) for the technology decisions.

## Technical Context

**Language/Version**: Python 3.12 (backend); TypeScript with React 18 (frontend)

**Primary Dependencies**: Django 5.x, Django Ninja; Vite, Tailwind CSS + shadcn/ui (`Card`, `Table`, `Badge`, `Input`, `Button`), TanStack Query, React Router

**Storage**: PostgreSQL 16. Reads `Visit` (`backend/visits/models.py`) and `Reminder` (`backend/interview_timer/models.py`); writes nothing. See [data-model.md](./data-model.md).

**Testing**: pytest + pytest-django (backend), Vitest + React Testing Library (frontend). Tests cover only the high-risk rules of this module: candidate email and phone are never sent to interviewers, and live view polling does not count as user activity.

**Target Platform**: Linux server running Django; current desktop browsers

**Project Type**: Web application (Django JSON API + React single-page app, same origin)

**Performance Goals**: Any visit change appears within 5 seconds (SC-001): 3-second poll plus one request. Time remaining is never more than 1 minute off (SC-002). An on-site candidate can be found in under 10 seconds (SC-003) with an in-browser search box.

**Constraints**: Interviewer responses never contain candidate email or phone (FR-010). Requests from the poll carry `X-Background-Poll: 1` and do not update the session `last_activity` value kept by the 006 session middleware. One query per request regardless of list size (no per-row queries).

**Scale/Scope**: One office; open visits in the tens at most; a handful of open live view screens. One endpoint, two pages (TA/admin live view, interviewer "My candidates").

## Constitution Check

No constitution has been ratified: `.specify/memory/constitution.md` is still the unfilled template, so no gates apply. Run `/speckit-constitution` to define project principles; this plan can then be re-checked against them.

## Project Structure

### Documentation (this feature)

```text
specs/004-live-view/
├── spec.md
├── plan.md              # This file
├── research.md          # Technology decisions
├── data-model.md        # Read model built from Visit and Reminder
├── quickstart.md        # Validation scenarios
├── contracts/
│   └── api.md           # GET /api/live-view
└── tasks.md             # Task list
```

### Source Code (repository root)

```text
backend/
├── portal/
│   └── api.py                      # mounts live_view router (edit)
└── live_view/
    ├── __init__.py
    ├── queries.py                  # open-visit query, reminder flag, interviewer filter
    ├── api.py                      # Ninja router, GET /api/live-view, TA/admin and interviewer schemas
    └── tests/
        ├── __init__.py
        ├── test_background_poll.py # polling does not update last_activity
        └── test_interviewer_view.py # no email/phone for interviewers, own visits only

frontend/src/
├── router.tsx                      # /live-view (TA, admin) and /my-candidates (interviewer) routes (edit)
├── components/layout/AppShell.tsx  # nav entries by role (edit)
└── features/live-view/
    ├── api.ts                      # response types, useLiveView hook (3 s poll, X-Background-Poll header)
    ├── api.test.ts                 # header and poll interval test
    ├── useCountdown.ts             # per-second countdown corrected by server_now
    ├── pages/
    │   ├── LiveViewPage.tsx        # TA/admin: search box, waiting card, in-interview card
    │   └── MyCandidatesPage.tsx    # interviewer: own waiting and in-interview visits
    └── components/
        ├── WaitingTable.tsx
        ├── InInterviewTable.tsx
        ├── TimeRemaining.tsx
        ├── VisitActions.tsx        # record interviewer, start, check out (hooks from 001-003)
        └── MyVisitsTable.tsx       # interviewer rows with "Mark finished" (003)
```

**Structure Decision**: Web application layout from the shared design. Backend code lives in the `backend/live_view/` package (a plain package with a Ninja router; it has no models, so it needs no migrations). The two response schemas stay in `backend/live_view/api.py` next to the single endpoint. Frontend code lives in `frontend/src/features/live-view/`. Actions shown on the live view (record interviewer, start interview, check out, mark finished) reuse the mutation hooks of modules 001, 002 and 003 from `frontend/src/features/checkin/api.ts`, `frontend/src/features/interview-timer/api.ts` and `frontend/src/features/checkout/api.ts`; this module only invalidates the `['live-view']` query after each one succeeds.

### Design notes

- **One endpoint, role-specific serialization.** The handler checks `request.user.role`. For `ta` and `admin` it serializes through `LiveViewResponse`; for `interviewer` it filters to `interviewer = request.user` and serializes through `InterviewerLiveViewResponse`, which declares no email or phone fields. The handler serializes explicitly with the chosen schema so that Ninja never picks between two shapes by trial.
- **Time remaining.** The server sends `limit_at` and `server_now`, not a computed remaining value. The browser keeps `offset = server_now - local clock at receipt` and shows `limit_at - (local clock + offset)`, ticking every second. The worker (module 002) runs every 15 seconds, so a visit can pass its limit for up to about 15 seconds before the extension or automatic checkout is written; during that gap the entry shows "Over limit" instead of a negative time.
- **Ordering.** Waiting: by `checked_in_at`, oldest first. In interview: by `limit_at`, nearest limit first.
- **Routes.** `/live-view` is guarded for `ta` and `admin`; an interviewer who opens it is sent to `/my-candidates` (spec US3 scenario 4). `/my-candidates` is guarded for `interviewer`.
- **Reminder flag for interviewers.** FR-010 does not list the "reminder not delivered" flag for interviewers, so the interviewer schema leaves it out.
