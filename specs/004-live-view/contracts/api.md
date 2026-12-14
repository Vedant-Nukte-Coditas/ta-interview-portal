# API Contract: Live View

All JSON. Authentication is the Django session cookie checked by Ninja `django_auth` (module 006). Times are UTC in ISO 8601; the frontend formats them in the office time zone.

## GET /api/live-view

Returns every open visit visible to the caller, split into waiting and in interview, and the server's current time.

In the examples below `<date>` stands for the date part of an ISO 8601 UTC timestamp.

### Roles

| Role | Access | Visits returned | Shape |
|------|--------|-----------------|-------|
| admin | Yes | All open visits | TA/admin |
| ta | Yes | All open visits | TA/admin |
| interviewer | Yes | Open visits where `interviewer` is the caller | Interviewer (no email, phone or checked-in-by) |

### Request headers

| Header | Value | Meaning |
|--------|-------|---------|
| `X-Background-Poll` | `1` | Sent by the frontend poll on every live view request. The 006 session middleware does not update `last_activity` for such requests, so an open live view does not keep a user signed in. The idle (2 hours) and midnight expiry checks still run, so an expired session gets 401. |

No query parameters. No request body.

### 200 response: TA and admin

```json
{
  "server_now": "<date>T10:00:00Z",
  "waiting": [
    {
      "id": 41,
      "candidate_name": "Asha Rao",
      "candidate_email": "asha@example.com",
      "candidate_phone": "+91 90000 00000",
      "role": "Backend Engineer",
      "interviewer": { "id": 7, "name": "Ravi Kumar" },
      "checked_in_at": "<date>T09:40:00Z",
      "checked_in_by": { "id": 3, "name": "TA Member" }
    }
  ],
  "in_interview": [
    {
      "id": 38,
      "candidate_name": "Jon Lee",
      "candidate_email": "jon@example.com",
      "candidate_phone": "+91 90000 00001",
      "role": "QA Engineer",
      "interviewer": { "id": 8, "name": "Meera Shah" },
      "checked_in_at": "<date>T07:50:00Z",
      "checked_in_by": { "id": 3, "name": "TA Member" },
      "interview_started_at": "<date>T08:00:00Z",
      "limit_at": "<date>T10:15:00Z",
      "extensions_used": 1,
      "reminder_not_delivered": true
    }
  ]
}
```

- `waiting[].interviewer` is `null` when no interviewer is recorded yet.
- `waiting` is ordered by `checked_in_at` ascending; `in_interview` by `limit_at` ascending.
- Empty lists are returned as `[]` when no one is on site.

### 200 response: interviewer

```json
{
  "server_now": "<date>T10:00:00Z",
  "waiting": [
    {
      "id": 41,
      "candidate_name": "Asha Rao",
      "role": "Backend Engineer",
      "checked_in_at": "<date>T09:40:00Z"
    }
  ],
  "in_interview": [
    {
      "id": 38,
      "candidate_name": "Jon Lee",
      "role": "QA Engineer",
      "checked_in_at": "<date>T07:50:00Z",
      "interview_started_at": "<date>T08:00:00Z",
      "limit_at": "<date>T10:15:00Z",
      "extensions_used": 1
    }
  ]
}
```

The keys `candidate_email`, `candidate_phone`, `checked_in_by`, `interviewer` and `reminder_not_delivered` never appear in this shape. The values of the candidate's email and phone never appear anywhere in the response body.

### Errors

| Status | When |
|--------|------|
| 401 | Not signed in; session ended by idle timeout, midnight or deactivation (module 006). The frontend API client redirects to `/login`. |

Every role has a view of this endpoint, so 403 is not returned. Field shapes follow [data-model.md](../data-model.md).

## Endpoints used from the live view (owned by other modules)

| Action | Endpoint | Module | Role |
|--------|----------|--------|------|
| Record or change interviewer (waiting only) | `PATCH /api/visits/{id}/interviewer` | 001 | TA, admin |
| Start interview | `POST /api/visits/{id}/start` | 002 | TA, admin |
| Check out | `POST /api/visits/{id}/checkout` | 003 | TA, admin |
| Mark finished (own in-interview visit) | `POST /api/visits/{id}/finish` | 003 | interviewer |

Their contracts are defined in those modules. After any of them succeeds, the live view refetches `GET /api/live-view` at once instead of waiting for the next poll.
