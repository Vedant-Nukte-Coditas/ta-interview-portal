from django.db.models import Exists, OuterRef

from interview_timer.models import Reminder
from visits.models import Visit


def open_visits(interviewer=None):
    """Everyone on site as (waiting, in_interview), from one query.

    Waiting is ordered by check-in time, in interview by limit. With `interviewer`, only that
    account's visits. `reminder_not_delivered` is true while a failed Reminder exists; it goes
    away with the visit because only open visits are listed.
    """
    visits = (
        Visit.objects.filter(checked_out_at__isnull=True)
        .select_related("candidate", "interviewer", "checked_in_by")
        .annotate(
            reminder_not_delivered=Exists(
                Reminder.objects.filter(visit=OuterRef("pk"), status=Reminder.Status.FAILED)
            )
        )
    )
    if interviewer is not None:
        visits = visits.filter(interviewer=interviewer)

    rows = list(visits.order_by("checked_in_at"))
    waiting = [v for v in rows if v.interview_started_at is None]
    in_interview = sorted(
        (v for v in rows if v.interview_started_at is not None), key=lambda v: v.limit_at
    )
    return waiting, in_interview
