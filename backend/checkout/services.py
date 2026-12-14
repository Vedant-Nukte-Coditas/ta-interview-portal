from django.db import transaction
from django.utils import timezone

from visits.models import Visit
from visits.rules import INTERVIEW_LIMIT, MAX_EXTENSIONS


class AlreadyCheckedOut(Exception):
    """The visit was closed before this call (or by a call that won the race)."""


def checkout_visit(visit_id, by_account=None, by_system=False):
    """Close a visit and record how it ended. The only code that writes the checkout fields.

    Give exactly one actor: an Account, or by_system=True for the automatic checkout.
    Roles and ownership are checked by the endpoints, not here.

    Safe inside a caller's open transaction: the timer worker calls this while holding
    SELECT ... FOR UPDATE on the same row, and the nested atomic block becomes a savepoint.
    Callers catch AlreadyCheckedOut and treat it as "someone else got there first":

    - ValueError: both or neither actor, or a system checkout of a visit that is not due.
    - AlreadyCheckedOut: the visit is closed; nothing was written.
    - Visit.DoesNotExist: no such visit.

    Outcome by the rules in data-model.md: a visit that never started left before the interview;
    otherwise elapsed time decides (extensions_used is not read for a person's checkout, because
    the worker may not have run yet); the system checkout always uses the limit time.
    """
    if (by_account is not None) == bool(by_system):
        raise ValueError("Give exactly one of by_account or by_system=True.")

    with transaction.atomic():
        visit = Visit.objects.select_for_update().get(pk=visit_id)
        if visit.checked_out_at is not None:
            raise AlreadyCheckedOut

        now = timezone.now()
        started = visit.interview_started_at
        if by_system:
            if (
                started is None
                or visit.extensions_used != MAX_EXTENSIONS
                or visit.limit_at is None
                or visit.limit_at > now
            ):
                raise ValueError("Visit is not due for automatic checkout.")
            checked_out_at, outcome = visit.limit_at, Visit.Outcome.AUTO_CHECKOUT
        elif started is None:
            checked_out_at, outcome = now, Visit.Outcome.LEFT_BEFORE_INTERVIEW
        elif now <= started + INTERVIEW_LIMIT:
            checked_out_at, outcome = now, Visit.Outcome.FINISHED_WITHIN_LIMIT
        else:
            checked_out_at, outcome = now, Visit.Outcome.FINISHED_DURING_EXTENSION

        total = None if started is None else checked_out_at - started
        changed = Visit.objects.filter(pk=visit.pk, checked_out_at__isnull=True).update(
            checked_out_at=checked_out_at,
            checked_out_by=by_account,
            checked_out_by_system=by_system,
            outcome=outcome,
            total_interview_time=total,
        )
        if not changed:
            raise AlreadyCheckedOut

    return Visit.objects.select_related("checked_out_by").get(pk=visit_id)
