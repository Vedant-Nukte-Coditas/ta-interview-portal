# Research: Live View

Portal stack: Django + Django Ninja (JSON API), PostgreSQL and one background worker on the backend; React + TypeScript (Vite), Tailwind CSS + shadcn/ui, TanStack Query, React Router and React Hook Form + Zod on the frontend.


## What this module needs

- Everyone on site, split into waiting and in interview, with time remaining, extensions used and a "reminder not delivered" flag.
- Changes appear within 5 seconds (SC-001).
- A TA member can find an on-site candidate in under 10 seconds (SC-003).
- Interviewers see only their own visits, never candidate email or phone (FR-010).

## Backend choices

| Need | Choice | Reason |
|------|--------|--------|
| Open visits endpoint | `GET /api/live-view` returning open visits, `limit_at` for each, and the server's current time | One request gives the screen everything it needs. |
| Fast query | Partial index on `visit(checked_in_at) WHERE checked_out_at IS NULL` | The open-visit list stays small and fast no matter how much history builds up. |
| "Reminder not delivered" | An `EXISTS` check for a failed `Reminder` row on each open visit | Read from module 002's data; no copy to keep in step. |
| Interviewer view | Same endpoint, filtered to the signed-in interviewer, using a schema without email or phone | The fields are never sent to an interviewer's browser, so no frontend mistake can show them. |
| Polling does not count as activity | The endpoint is marked as a background request, so it does not reset the 2-hour idle timer (module 006) | Otherwise a live view left open would keep a user signed in forever. |

## Frontend choices

| Need | Choice | Reason |
|------|--------|--------|
| Updates within 5 seconds | TanStack Query with `refetchInterval: 3000` | Meets the 5-second target. For one office with a handful of open screens, that is a few requests per second at most. TanStack Query also pauses polling in hidden tabs. |
| Time remaining | A small `useCountdown` hook that counts down from `limit_at` every second, corrected by the server time sent with each refresh | Smooth countdown without asking the server, and a wrong device clock cannot skew it. |
| Layout | Two shadcn/ui `Card` sections (waiting, in interview), each with a `Table`; badges for extensions and failed reminders | Clear split matching the spec. |
| Finding a candidate fast | A search box that filters the loaded list in the browser | Instant results; the open list is always small. |

## Not used, and why

- No WebSockets or Django Channels: they need an extra server type and connection handling, and polling meets the 5-second target. Switch to server-sent events if many more screens are open at once.
