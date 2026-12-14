from ninja import Query, Router

from accounts.errors import ApiError
from accounts.models import Account, Role
from accounts.permissions import require_role
from visits.models import Candidate, Visit
from visits.services import active_interviewer

from . import queries
from .schemas import (
    PAGE_SIZE,
    DateRangeIn,
    HistoryFilterIn,
    InterviewerRefOut,
    Page,
    PagedRangeIn,
    VisitEditIn,
    VisitRowInterviewer,
    VisitRowTA,
    interviewer_row,
    ta_row,
)

# No DELETE route, no export and no edit log, on purpose (FR-004, FR-006, FR-007).
router = Router()


def _staff_only(request):
    require_role(request, Role.TA, Role.ADMIN)


@router.get("/visits/history", response=Page[VisitRowTA])
def visit_history(request, filters: Query[HistoryFilterIn]):
    _staff_only(request)
    rows, total = queries.paginate(queries.visit_history(filters), filters.page)
    return {
        "items": [ta_row(v) for v in rows],
        "total": total,
        "page": filters.page,
        "page_size": PAGE_SIZE,
    }


@router.get("/candidates/{email}/visits")
def candidate_history(request, email: str):
    _staff_only(request)
    candidate = Candidate.objects.filter(email=email.strip().lower()).first()
    if candidate is None:
        raise ApiError(404, "No candidate with this email.", "not_found")
    visits = queries.candidate_visits(candidate.email)
    return {"candidate_email": candidate.email, "items": [ta_row(v) for v in visits]}


@router.get("/interviewers/{interviewer_id}/visits")
def interviewer_history(request, interviewer_id: int, dates: Query[DateRangeIn]):
    _staff_only(request)
    account = Account.objects.filter(pk=interviewer_id, role=Role.INTERVIEWER).first()
    if account is None:
        raise ApiError(404, "Interviewer not found.", "not_found")
    visits = queries.interviewer_visits(account.pk, dates.from_, dates.to)
    return {
        "interviewer": InterviewerRefOut(
            id=account.id, name=account.name, is_active=account.is_active
        ),
        "items": [ta_row(v) for v in visits],
    }


@router.get("/me/past-visits", response=Page[VisitRowInterviewer])
def my_past_visits(request, filters: Query[PagedRangeIn]):
    require_role(request, Role.INTERVIEWER)
    visits = queries.my_past_visits(request.user, filters.from_, filters.to)
    rows, total = queries.paginate(visits, filters.page)
    return {
        "items": [interviewer_row(v) for v in rows],
        "total": total,
        "page": filters.page,
        "page_size": PAGE_SIZE,
    }


@router.patch("/visits/{visit_id}", response=VisitRowTA)
def edit_visit(request, visit_id: int, data: VisitEditIn):
    """Correct name, phone, role or interviewer on a checked-out visit. Nothing is logged."""
    _staff_only(request)
    changes = data.model_dump(exclude_unset=True)
    if "interviewer_id" in changes:
        active_interviewer(changes["interviewer_id"])  # 400 unless an active interviewer
    changed = Visit.objects.filter(pk=visit_id, checked_out_at__isnull=False).update(**changes)
    if not changed:
        if not Visit.objects.filter(pk=visit_id).exists():
            raise ApiError(404, "Visit not found.", "not_found")
        raise ApiError(409, "Only a checked-out visit can be edited.", "not_checked_out")
    return ta_row(queries.ta_base_queryset().get(pk=visit_id))
