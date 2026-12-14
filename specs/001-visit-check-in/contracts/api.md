# API Contract: Visit Check-in

All endpoints are JSON under `/api`, served by the Ninja router in `backend/visits/api.py`.

**Common rules**

- Auth: Django session cookie (`django_auth`). Unsafe methods send the `X-CSRFToken` header (token from `GET /api/csrf`, module 006).
- Role: `ta` or `admin` for every endpoint here. Other roles get 403.
- Error status codes: 400 validation, 401 not signed in (or account deactivated), 403 wrong role, 404 not found, 409 conflict.
- Error body: `{"detail": "<message>"}`. For 400 validation errors, `detail` is a list of `{"loc": [..., "<field>"], "msg": "<message>"}` so the form can show each error next to its field.
- Times are ISO 8601 in UTC. The frontend formats them in the office time zone (`src/lib/time.ts`).
- Emails are trimmed and lowercased by the server before any lookup or write.

Shared object shapes:

```text
InterviewerRef   { id: int, name: string }
Visit            { id: int, candidate_email: string, candidate_name: string, candidate_phone: string,
                   role: string, checked_in_at: datetime, checked_in_by: { id: int, name: string },
                   interviewer: InterviewerRef | null, status: "waiting" | "in_interview" | "checked_out" }
Interviewer      { id: int, name: string, email: string, is_active: bool, has_password: bool }
```

`has_password` is false while the interviewer has never set a password. The interviewer list uses it to offer "resend invite".

---

## POST /api/visits - check in a candidate

Role: ta, admin

Request:

| Field | Type | Rules |
|-------|------|-------|
| email | string | Required, valid email address |
| name | string | Required, not blank after trim, max 200 |
| phone | string | Required, not blank after trim, max 32 |
| role | string | Required, not blank after trim, max 200 |
| interviewer_id | int \| null | Optional. If given, must be an active account with `role = interviewer` |

Response `201`: `Visit` (status `waiting`, `checked_in_at` = server time, `checked_in_by` = caller).

Errors:

| Status | When |
|--------|------|
| 400 | Missing or blank field, invalid email, or `interviewer_id` that is not an active interviewer |
| 409 | The candidate with this email already has a visit that is not checked out. `detail`: "This candidate is already on site." |

Side effects: creates the `Candidate` if the email is new. Does not start any timer.

---

## GET /api/candidates/{email}/last-visit - pre-fill for a returning candidate

Role: ta, admin

Path: `email` (URL-encoded; matched lowercase).

Response `200`: `{ name: string, phone: string }` from the candidate's visit with the latest `checked_in_at`.

Errors: `404` if no candidate has this email.

---

## PATCH /api/visits/{id}/interviewer - record or replace the interviewer

Role: ta, admin

Request:

| Field | Type | Rules |
|-------|------|-------|
| interviewer_id | int | Required. Must be an active account with `role = interviewer` |

Response `200`: `Visit`.

Errors:

| Status | When |
|--------|------|
| 400 | `interviewer_id` missing or not an active interviewer |
| 404 | Visit does not exist |
| 409 | Visit is in interview or checked out. `detail`: "The interviewer cannot be changed after the interview has started." |

The update is guarded (`WHERE interview_started_at IS NULL AND checked_out_at IS NULL`). A page left open from before the start still gets 409.

---

## GET /api/interviewers?active=true|false - list interviewers

Role: ta, admin

Query: `active` (optional). `true` returns active interviewers only, `false` returns deactivated ones only, and omitting it returns all.

Response `200`: `Interviewer[]`, ordered by name.

---

## POST /api/interviewers - add an interviewer

Role: ta, admin

Request:

| Field | Type | Rules |
|-------|------|-------|
| name | string | Required, not blank after trim, max 200 |
| email | string | Required, valid email address, not used by any account of any role |

Response `201`: `Interviewer` (`is_active` true, `has_password` false).

Errors:

| Status | When |
|--------|------|
| 400 | Missing name or invalid email |
| 409 | Email already used by any account. `detail`: "This email is already in use." |

Side effects: creates the `Account` (`role = interviewer`, unusable password) and, after commit, sends the invite email through module 006.

---

## PATCH /api/interviewers/{id} - edit an interviewer

Role: ta, admin

Request (at least one field):

| Field | Type | Rules |
|-------|------|-------|
| name | string | Optional. Not blank after trim, max 200 |
| email | string | Optional. Valid email, not used by any other account |

Response `200`: `Interviewer`.

Errors:

| Status | When |
|--------|------|
| 400 | Blank name, invalid email, or empty body |
| 404 | No account with this id and `role = interviewer` |
| 409 | Email already used by another account |

Side effects: a changed email becomes the login email. The password is unchanged. Unused invite and reset links stop working (module 006). If `has_password` is false, a new invite goes to the new email after commit. Name changes show everywhere the interviewer appears, because visits reference the account.

---

## POST /api/interviewers/{id}/deactivate

Role: ta, admin

Request: empty body.

Response `200`: `Interviewer` with `is_active` false. Idempotent: deactivating an already deactivated interviewer returns 200.

Errors: `404` if there is no account with this id and `role = interviewer`.

Effect: the interviewer can no longer be picked. Visits that already record them keep them. Their next request gets 401 (module 006 session middleware).

---

## POST /api/interviewers/{id}/reactivate

Role: ta, admin

Request: empty body.

Response `200`: `Interviewer` with `is_active` true. Idempotent.

Errors: `404` if there is no account with this id and `role = interviewer`.

---

## Used by this module, owned elsewhere

- `POST /api/accounts/{id}/resend-invite` (006): "resend invite" on the interviewer list.
- `POST /api/visits/{id}/start` (002): refuses a start without an interviewer (409).

There is no `DELETE` endpoint for interviewers, visits or candidates.
