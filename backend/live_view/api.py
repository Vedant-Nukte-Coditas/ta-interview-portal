from datetime import datetime

from django.utils import timezone
from ninja import Router, Schema

from accounts.models import Role
from visits.schemas import InterviewerRef

from .queries import open_visits

router = Router()


def _ref(account) -> InterviewerRef:
    return InterviewerRef(id=account.id, name=account.name)


# TA and admin: everything about each open visit.
class WaitingEntry(Schema):
    id: int
    candidate_name: str
    candidate_email: str
    candidate_phone: str
    role: str
    interviewer: InterviewerRef | None
    checked_in_at: datetime
    checked_in_by: InterviewerRef


class InInterviewEntry(WaitingEntry):
    interview_started_at: datetime
    limit_at: datetime
    extensions_used: int
    reminder_not_delivered: bool


class LiveViewResponse(Schema):
    server_now: datetime
    waiting: list[WaitingEntry]
    in_interview: list[InInterviewEntry]


# Interviewer: these schemas declare no email, phone, checked-in-by, interviewer or reminder
# field, so those values cannot be serialized for an interviewer.
class InterviewerWaitingEntry(Schema):
    id: int
    candidate_name: str
    role: str
    checked_in_at: datetime


class InterviewerInInterviewEntry(InterviewerWaitingEntry):
    interview_started_at: datetime
    limit_at: datetime
    extensions_used: int


class InterviewerLiveViewResponse(Schema):
    server_now: datetime
    waiting: list[InterviewerWaitingEntry]
    in_interview: list[InterviewerInInterviewEntry]


def _ta_fields(v):
    return {
        "id": v.id,
        "candidate_name": v.candidate_name,
        "candidate_email": v.candidate.email,
        "candidate_phone": v.candidate_phone,
        "role": v.role,
        "interviewer": _ref(v.interviewer) if v.interviewer else None,
        "checked_in_at": v.checked_in_at,
        "checked_in_by": _ref(v.checked_in_by),
    }


def _interviewer_fields(v):
    return {
        "id": v.id,
        "candidate_name": v.candidate_name,
        "role": v.role,
        "checked_in_at": v.checked_in_at,
    }


@router.get("/live-view", response=LiveViewResponse | InterviewerLiveViewResponse)
def live_view(request):
    """Open visits. Interviewers get only their own, without the candidate's contact details."""
    if request.user.role == Role.INTERVIEWER:
        waiting, in_interview = open_visits(interviewer=request.user)
        return InterviewerLiveViewResponse(
            server_now=timezone.now(),
            waiting=[InterviewerWaitingEntry(**_interviewer_fields(v)) for v in waiting],
            in_interview=[
                InterviewerInInterviewEntry(
                    **_interviewer_fields(v),
                    interview_started_at=v.interview_started_at,
                    limit_at=v.limit_at,
                    extensions_used=v.extensions_used,
                )
                for v in in_interview
            ],
        )

    waiting, in_interview = open_visits()
    return LiveViewResponse(
        server_now=timezone.now(),
        waiting=[WaitingEntry(**_ta_fields(v)) for v in waiting],
        in_interview=[
            InInterviewEntry(
                **_ta_fields(v),
                interview_started_at=v.interview_started_at,
                limit_at=v.limit_at,
                extensions_used=v.extensions_used,
                reminder_not_delivered=v.reminder_not_delivered,
            )
            for v in in_interview
        ],
    )
