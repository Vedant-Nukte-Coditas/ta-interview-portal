from datetime import datetime, timedelta

from ninja import Router, Schema

from accounts.errors import ApiError
from accounts.models import Role
from accounts.permissions import require_role
from visits.models import Visit
from visits.schemas import InterviewerRef

from .services import AlreadyCheckedOut, checkout_visit

router = Router()


class CheckoutResult(Schema):
    """No candidate email or phone, so this is safe for interviewers too."""

    id: int
    checked_out_at: datetime
    checked_out_by: InterviewerRef | None
    checked_out_by_system: bool
    outcome: str
    total_interview_time: timedelta | None


def _result(visit) -> CheckoutResult:
    who = visit.checked_out_by
    return CheckoutResult(
        id=visit.id,
        checked_out_at=visit.checked_out_at,
        checked_out_by=InterviewerRef(id=who.id, name=who.name) if who else None,
        checked_out_by_system=visit.checked_out_by_system,
        outcome=visit.outcome,
        total_interview_time=visit.total_interview_time,
    )


def _check_out(visit_id, account) -> CheckoutResult:
    try:
        return _result(checkout_visit(visit_id, by_account=account))
    except Visit.DoesNotExist:
        raise ApiError(404, "Visit not found.", "not_found") from None
    except AlreadyCheckedOut:
        raise ApiError(409, "This visit is already checked out.", "already_checked_out") from None


@router.post("/visits/{visit_id}/checkout", response=CheckoutResult)
def checkout(request, visit_id: int):
    require_role(request, Role.TA, Role.ADMIN)
    return _check_out(visit_id, request.user)


@router.post("/visits/{visit_id}/finish", response=CheckoutResult)
def finish(request, visit_id: int):
    """The visit's own interviewer marks the interview finished."""
    require_role(request, Role.INTERVIEWER)
    visit = Visit.objects.filter(pk=visit_id).first()
    if visit is None:
        raise ApiError(404, "Visit not found.", "not_found")
    if visit.interviewer_id != request.user.id:  # whatever the visit's state
        raise ApiError(403, "This is not your interview.", "forbidden")
    if visit.checked_out_at is not None:
        raise ApiError(409, "This visit is already checked out.", "already_checked_out")
    if visit.interview_started_at is None:
        raise ApiError(403, "The interview has not started.", "forbidden")
    return _check_out(visit_id, request.user)
