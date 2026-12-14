# Contracts: Visit Checkout & Outcome

Two HTTP endpoints under `/api` and one internal Python function used by both endpoints and by the module 002 worker. Field rules are in [data-model.md](../data-model.md).

## Common rules

- JSON only. Session cookie auth (Ninja `django_auth`); unsafe methods need the `X-CSRFToken` header (cookie from `GET /api/csrf`). Both are set up by module 006.
- Errors use Ninja's body `{"detail": "<message>"}` with status 400 validation, 401 not signed in, 403 wrong role or not allowed, 404 visit not found, 409 conflict.
- Neither endpoint takes a request body. The outcome is never accepted from the client.

## Response schema: `CheckoutResult`

Defined in `backend/checkout/api.py`. It contains no candidate email and no candidate phone, so the same schema is safe for TA, admin and interviewer responses.

| Field | Type | Notes |
|-------|------|-------|
| `id` | integer | Visit id |
| `checked_out_at` | string, ISO 8601 UTC | |
| `checked_out_by` | object `{ "id": integer, "name": string }` or null | null for system checkout |
| `checked_out_by_system` | boolean | |
| `outcome` | string | One of the four `Visit.Outcome` values |
| `total_interview_time` | string, ISO 8601 duration (e.g. `PT1H42M10S`) or null | null for `left_before_interview` |

## POST /api/visits/{id}/checkout

Check a candidate out. Roles: TA member, admin (`require_role("ta", "admin")` from module 006).

| Status | When |
|--------|------|
| 200 | Visit was waiting or in interview; now closed. Body: `CheckoutResult`. |
| 401 | Not signed in |
| 403 | Signed in as an interviewer |
| 404 | No visit with this id |
| 409 | Visit already checked out. `{"detail": "This visit is already checked out."}` Nothing changes. |

Outcome: `left_before_interview` for a waiting visit; otherwise `finished_within_limit` if checkout time <= `interview_started_at + 2h`, else `finished_during_extension` (rules 4-6 in data-model.md; `extensions_used` is not used for a person's checkout).

## POST /api/visits/{id}/finish

The visit's interviewer marks their own interview finished, which checks the candidate out. Role: interviewer.

| Status | When |
|--------|------|
| 200 | Visit is in interview and its `interviewer` is the signed-in account; now closed. Body: `CheckoutResult`. |
| 401 | Not signed in |
| 403 | Signed in as TA member or admin (they use `/checkout`); visit belongs to another interviewer; visit is waiting |
| 404 | No visit with this id |
| 409 | The signed-in interviewer's own visit is already checked out. Nothing changes. |

Order of checks: role, then visit exists (404), then ownership (403), then already checked out (409), then waiting (403). A visit owned by another interviewer always answers 403, whatever its state.

## Internal contract: `checkout_visit`

Module: `backend/checkout/services.py`

```python
class AlreadyCheckedOut(Exception): ...

def checkout_visit(visit_id: int, by_account: Account | None = None, by_system: bool = False) -> Visit: ...
```

**Arguments**

- Exactly one of `by_account` (an `Account`) or `by_system=True` must be given; otherwise `ValueError`.
- The function does not check roles or ownership. Endpoints do that before calling it.

**Guarantees**

1. Runs in `transaction.atomic()`. Safe to call inside a caller's open transaction (the 002 worker calls it while holding `SELECT ... FOR UPDATE SKIP LOCKED` on the same row; the nested block becomes a savepoint and the row lock is already held).
2. Reads the visit with `select_for_update()`, so `interview_started_at` and `extensions_used` cannot change between reading them and writing the outcome.
3. Writes with a guarded `UPDATE ... WHERE id = %s AND checked_out_at IS NULL` and checks the row count. At most one checkout ever succeeds for a visit.
4. Computes `outcome`, `checked_out_at` and `total_interview_time` by the rules in data-model.md, in this order: `interview_started_at` null -> `left_before_interview`; `by_system` -> `auto_checkout_after_second_extension`; `checked_out_at <= interview_started_at + 2h` -> `finished_within_limit`; else `finished_during_extension`. For `by_system=True`, `checked_out_at = limit_at` (not `now()`) regardless of when the function runs, so system checkout time is start + 2h30m and `total_interview_time` is 2h30m.
5. Sends no email and touches no other table.

**Return value**: the updated `Visit` instance, reloaded from the database.

**Errors**

| Raised | When | Endpoint mapping | Worker handling |
|--------|------|------------------|-----------------|
| `Visit.DoesNotExist` | No visit with `visit_id` | 404 | Not expected (worker selected the row) |
| `AlreadyCheckedOut` | Visit is already closed (lost the race) | 409 | Skip the visit; no reminder, no retry |
| `ValueError` | Both or neither actor given; `by_system=True` on a visit that is not in interview with `extensions_used = 2` and `limit_at <= now` | 500 (programming error) | Log and skip |

**Caller in module 002** (`backend/interview_timer/management/commands/run_timer_worker.py`): for each due visit with `extensions_used = 2`, call `checkout_visit(visit.id, by_system=True)` and catch `AlreadyCheckedOut`.
