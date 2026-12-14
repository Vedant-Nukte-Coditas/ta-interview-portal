from datetime import timedelta

from django.db import transaction
from django.db.models import F
from django.db.models.functions import Now
from django.utils import timezone

from accounts.errors import ApiError
from checkout.services import AlreadyCheckedOut, checkout_visit
from visits.models import Visit
from visits.rules import EXTENSION, INTERVIEW_LIMIT, MAX_EXTENSIONS

from .emails import send_reminder
from .models import Reminder

# A reminder is only worth sending close to the moment the limit was crossed.
SEND_WITHIN = timedelta(minutes=1)


def start_interview(visit_id):
    """Start the timer. One guarded UPDATE decides, so two simultaneous starts give one winner.

    The interviewer's is_active is not checked: one deactivated after assignment can still
    take the interview. Both timestamps come from the database clock (Postgres now() is the
    same value for the whole statement).
    """
    changed = Visit.objects.filter(
        id=visit_id,
        interviewer__isnull=False,
        interview_started_at__isnull=True,
        checked_out_at__isnull=True,
    ).update(interview_started_at=Now(), limit_at=Now() + INTERVIEW_LIMIT)
    if changed:
        return Visit.objects.get(pk=visit_id)

    visit = Visit.objects.filter(pk=visit_id).first()
    if visit is None:
        raise ApiError(404, "Visit not found.", "not_found")
    if visit.checked_out_at is not None:
        raise ApiError(409, "The visit is already checked out.", "already_checked_out")
    if visit.interview_started_at is not None:
        raise ApiError(409, "The interview has already started.", "already_started")
    raise ApiError(409, "Record an interviewer before starting the interview.", "no_interviewer")


def _apply_extension(visit):
    """Extension n -> n+1, guarded so a person's checkout (or another worker) wins.

    Returns the new Reminder, created as failed, or None when no row changed.
    """
    n = visit.extensions_used
    changed = Visit.objects.filter(
        pk=visit.pk, checked_out_at__isnull=True, extensions_used=n
    ).update(extensions_used=n + 1, limit_at=F("limit_at") + EXTENSION)
    if not changed:
        return None
    return Reminder.objects.create(
        visit=visit, number=n + 1, attempted_at=Now(), status=Reminder.Status.FAILED
    )


def process_next_due_visit():
    """One worker step. Returns True when a due visit was handled, False when none is left.

    Several workers are safe: SKIP LOCKED plus the guarded update make each step happen once.
    """
    with transaction.atomic():
        visit = (
            Visit.objects.select_for_update(skip_locked=True, of=("self",))
            .select_related("candidate")
            .filter(
                checked_out_at__isnull=True,
                interview_started_at__isnull=False,
                limit_at__lte=Now(),
            )
            .order_by("limit_at")
            .first()
        )
        if visit is None:
            return False
        if visit.extensions_used >= MAX_EXTENSIONS:
            # The second extension ran out: checkout_visit is the only code that closes a visit.
            try:
                checkout_visit(visit.pk, by_system=True)
            except AlreadyCheckedOut:
                pass  # a person got there first; nothing to do and nothing to send
            return True
        crossed = visit.limit_at
        reminder = _apply_extension(visit)

    # After commit: the extension is kept even if the email fails or the process dies here.
    # The Reminder row stays "failed" (not delivered) unless the SMTP server accepts the email.
    if (
        reminder
        and timezone.now() - crossed <= SEND_WITHIN
        and send_reminder(visit, reminder.number)
    ):
        Reminder.objects.filter(pk=reminder.pk).update(status=Reminder.Status.SENT)
    return True
