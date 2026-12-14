# API Contract: Visit History & Records

All endpoints are JSON under `/api`, served by the Ninja router in `backend/history/api.py`. Authentication is the Django session cookie (`django_auth`, module 006). PATCH requests must send the `X-CSRFToken` header.

Common errors (shared design brief):

| Code | When |
|------|------|
| 400 | Validation error: bad date, unknown outcome, page < 1, unknown or forbidden field in a PATCH body, invalid interviewer |
| 401 | Not signed in or session ended (006) |
| 403 | Signed in with the wrong role |
| 404 | Visit, candidate or interviewer not found |
| 409 | Conflict: PATCH on a visit that is not checked out |

Dates in query strings are `YYYY-MM-DD` in the office time zone and filter on check-in date, inclusive at both ends. Timestamps in responses are ISO 8601 in UTC; the frontend shows them in office time with `frontend/src/lib/time.ts`.

Response shapes `VisitRowTA`, `VisitRowInterviewer` and `Page[T]` are defined in [data-model.md](../data-model.md#read-models).

Outcome values: `finished_within_limit`, `finished_during_extension`, `auto_checkout_after_second_extension`, `left_before_interview`.

---

## GET /api/visits/history

Visit history (US1, FR-001, FR-008, FR-009). Checked-out visits only.

**Roles**: `ta`, `admin`. Interviewer: 403.

**Query**

| Name | Type | Required | Meaning |
|------|------|----------|---------|
| `from` | date | no | Check-in date on or after |
| `to` | date | no | Check-in date on or before |
| `candidate` | string | no | Case-insensitive substring of candidate email or name |
| `interviewer` | int | no | Interviewer account id (active or deactivated) |
| `role` | string | no | Case-insensitive substring of role |
| `outcome` | enum | no | One of the four outcome values |
| `page` | int | no | 1-based, default 1 |

**200**: `Page[VisitRowTA]`, 50 per page, newest check-in first. No matches: `{"items": [], "total": 0, "page": 1, "page_size": 50}`.

**400**: `from` after `to`, malformed date, unknown outcome, page < 1.

## GET /api/candidates/{email}/visits

Candidate history (US2, FR-002, FR-010). All visits of the candidate, including an open one, newest first.

**Roles**: `ta`, `admin`. Interviewer: 403.

**Path**: `email`, URL-encoded; matched after lowercasing.

**200**: `{ "candidate_email": string, "items": VisitRowTA[] }`. Not paged (a single candidate has few visits).

**404**: no candidate with this email.

## GET /api/interviewers/{id}/visits

Interviewer history (US3, FR-003). Visits whose interview this interviewer started; `left_before_interview` visits are never included.

**Roles**: `ta`, `admin`. Interviewer: 403.

**Path**: `id`, account id with `role = interviewer` (active or deactivated).

**Query**: `from`, `to` (dates, optional, as above).

**200**: `{ "interviewer": {id, name, is_active}, "items": VisitRowTA[] }`, newest check-in first. Not paged, as in the shared design brief.

**404**: no interviewer account with this id.

## GET /api/me/past-visits

The signed-in interviewer's own past candidates (US3a, FR-012): checked-out visits whose interview they took. `left_before_interview` visits are never included.

**Roles**: `interviewer` only. TA member or admin: 403.

**Query**: `from`, `to` (dates, optional), `page` (int, default 1).

**200**: `Page[VisitRowInterviewer]`, 50 per page, newest check-in first, only checked-out visits whose `interviewer` is the signed-in account. The response never contains `candidate_email` or `candidate_phone`.

## PATCH /api/visits/{id}

Edit a checked-out visit (US4, FR-005, FR-006).

**Roles**: `ta`, `admin`. Interviewer: 403.

**Request body**: any non-empty subset of

| Field | Type | Rule |
|-------|------|------|
| `candidate_name` | string | trimmed, not empty |
| `candidate_phone` | string | trimmed, not empty |
| `role` | string | trimmed, not empty |
| `interviewer_id` | int | active account with `role = interviewer`; null not allowed |

Any other key (for example `candidate_email`, `checked_in_at`, `outcome`, `extensions_used`, `checked_out_by`) makes the whole request fail with 400 and nothing is saved. An empty body is 400.

**200**: the updated `VisitRowTA`.

**400**: forbidden or unknown field, empty body, empty string, interviewer missing, not an interviewer or deactivated.

**404**: no visit with this id.

**409**: the visit is waiting or in interview (not checked out).

No edit is logged (FR-006). There is no `DELETE` on visits and no export endpoint (FR-004, FR-007).
