from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Q

from visits.models import Visit

from .schemas import PAGE_SIZE


def office_date_range(start, end):
    """Office-time dates (inclusive) to a UTC-comparable half-open interval on checked_in_at."""
    office = ZoneInfo(settings.TIME_ZONE)
    lower = datetime.combine(start, time.min, tzinfo=office) if start else None
    upper = datetime.combine(end + timedelta(days=1), time.min, tzinfo=office) if end else None
    return lower, upper


def _in_range(visits, start, end):
    lower, upper = office_date_range(start, end)
    if lower:
        visits = visits.filter(checked_in_at__gte=lower)
    if upper:
        visits = visits.filter(checked_in_at__lt=upper)
    return visits


def ta_base_queryset():
    """Fixed query count per page: joins for the people, one prefetch for the reminders."""
    return Visit.objects.select_related(
        "candidate", "checked_in_by", "interviewer", "checked_out_by"
    ).prefetch_related("reminders")


def paginate(visits, page):
    total = visits.count()
    start = (page - 1) * PAGE_SIZE
    return list(visits[start : start + PAGE_SIZE]), total


NEWEST_FIRST = ("-checked_in_at", "-id")


def visit_history(f):
    visits = _in_range(ta_base_queryset().filter(checked_out_at__isnull=False), f.from_, f.to)
    if f.candidate:
        visits = visits.filter(
            Q(candidate__email__icontains=f.candidate) | Q(candidate_name__icontains=f.candidate)
        )
    if f.interviewer is not None:
        visits = visits.filter(interviewer_id=f.interviewer)
    if f.role:
        visits = visits.filter(role__icontains=f.role)
    if f.outcome:
        visits = visits.filter(outcome=f.outcome)
    return visits.order_by(*NEWEST_FIRST)


def candidate_visits(email):
    """All visits of one candidate, including an open one."""
    return ta_base_queryset().filter(candidate__email=email.strip().lower()).order_by(*NEWEST_FIRST)


def interviewer_visits(interviewer_id, start, end):
    """Visits whose interview this interviewer started (so never "left before the interview")."""
    visits = ta_base_queryset().filter(
        interviewer_id=interviewer_id, interview_started_at__isnull=False
    )
    return _in_range(visits, start, end).order_by(*NEWEST_FIRST)


def my_past_visits(account, start, end):
    """The interviewer's own finished interviews. Selects no candidate email or phone columns."""
    visits = Visit.objects.filter(
        interviewer=account, checked_out_at__isnull=False, interview_started_at__isnull=False
    ).only(
        "id",
        "candidate_name",
        "role",
        "checked_in_at",
        "interview_started_at",
        "checked_out_at",
        "extensions_used",
        "outcome",
        "total_interview_time",
    )
    return _in_range(visits, start, end).order_by(*NEWEST_FIRST)
