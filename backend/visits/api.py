from ninja import Router

from accounts.errors import ApiError
from accounts.models import Account, Role
from accounts.permissions import require_role

from . import services
from .models import Visit
from .schemas import (
    AssignInterviewerIn,
    CheckInIn,
    InterviewerCreateIn,
    InterviewerOut,
    InterviewerUpdateIn,
    LastVisitOut,
    VisitOut,
    visit_out,
)

router = Router()


def _staff_only(request):
    require_role(request, Role.TA, Role.ADMIN)


@router.get("/interviewers", response=list[InterviewerOut])
def list_interviewers(request, active: bool | None = None):
    _staff_only(request)
    accounts = Account.objects.filter(role=Role.INTERVIEWER).order_by("name")
    if active is not None:
        accounts = accounts.filter(is_active=active)
    return accounts


@router.post("/visits", response={201: VisitOut})
def check_in(request, data: CheckInIn):
    _staff_only(request)
    visit = services.check_in(
        request.user, data.email, data.name, data.phone, data.role, data.interviewer_id
    )
    visit.checked_in_by = request.user
    return 201, visit_out(visit)


@router.get("/candidates/{email}/last-visit", response=LastVisitOut)
def last_visit(request, email: str):
    _staff_only(request)
    visit = (
        Visit.objects.filter(candidate__email=email.strip().lower())
        .order_by("-checked_in_at")
        .first()
    )
    if visit is None:
        raise ApiError(404, "No earlier visit for this email.", "not_found")
    return {"name": visit.candidate_name, "phone": visit.candidate_phone}


@router.post("/interviewers", response={201: InterviewerOut})
def add_interviewer(request, data: InterviewerCreateIn):
    _staff_only(request)
    return 201, services.add_interviewer(data.name, data.email)


@router.patch("/interviewers/{account_id}", response=InterviewerOut)
def update_interviewer(request, account_id: int, data: InterviewerUpdateIn):
    _staff_only(request)
    return services.update_interviewer(account_id, data.name, data.email)


@router.post("/interviewers/{account_id}/deactivate", response=InterviewerOut)
def deactivate_interviewer(request, account_id: int):
    _staff_only(request)
    return services.set_interviewer_active(account_id, False)


@router.post("/interviewers/{account_id}/reactivate", response=InterviewerOut)
def reactivate_interviewer(request, account_id: int):
    _staff_only(request)
    return services.set_interviewer_active(account_id, True)


@router.patch("/visits/{visit_id}/interviewer", response=VisitOut)
def assign_interviewer(request, visit_id: int, data: AssignInterviewerIn):
    _staff_only(request)
    return visit_out(services.assign_interviewer(visit_id, data.interviewer_id))
