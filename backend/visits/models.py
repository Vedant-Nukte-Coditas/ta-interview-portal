from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class Candidate(models.Model):
    """One person, identified by lowercase email. Name and phone live on each visit."""

    email = models.EmailField(max_length=254, unique=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(email=Lower("email")), name="candidate_email_lower"
            ),
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)


class Outcome(models.TextChoices):
    FINISHED_WITHIN_LIMIT = "finished_within_limit", "Finished within the 2 hours"
    FINISHED_DURING_EXTENSION = "finished_during_extension", "Finished during an extension"
    AUTO_CHECKOUT = (
        "auto_checkout_after_second_extension",
        "Checked out automatically after the second extension ran out",
    )
    LEFT_BEFORE_INTERVIEW = "left_before_interview", "Left before the interview started"


class Visit(models.Model):
    Outcome = Outcome  # available as Visit.Outcome; module level so Meta can use it

    candidate = models.ForeignKey(Candidate, on_delete=models.PROTECT, related_name="visits")
    candidate_name = models.CharField(max_length=200)
    candidate_phone = models.CharField(max_length=32)
    role = models.CharField(max_length=200)
    checked_in_at = models.DateTimeField(default=timezone.now)  # server time, never from the client
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    interviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    interview_started_at = models.DateTimeField(null=True, blank=True)  # written by module 002
    checked_out_at = models.DateTimeField(null=True, blank=True)  # written by module 003
    # Written by module 002: start + 2h, plus 15 minutes per extension (the worker adds them).
    limit_at = models.DateTimeField(null=True, blank=True)
    extensions_used = models.SmallIntegerField(default=0)
    # Written only by checkout.services.checkout_visit (module 003).
    checked_out_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    checked_out_by_system = models.BooleanField(default=False)
    outcome = models.CharField(max_length=40, choices=Outcome.choices, null=True, blank=True)
    total_interview_time = models.DurationField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["candidate"],
                condition=models.Q(checked_out_at__isnull=True),
                name="visit_one_open_per_candidate",
            ),
            models.CheckConstraint(
                condition=models.Q(interview_started_at__isnull=True)
                | models.Q(interviewer__isnull=False),
                name="visit_started_needs_interviewer",
            ),
            models.CheckConstraint(
                condition=models.Q(extensions_used__gte=0) & models.Q(extensions_used__lte=2),
                name="visit_extensions_0_to_2",
            ),
            models.CheckConstraint(
                condition=models.Q(outcome__isnull=True) | models.Q(outcome__in=Outcome.values),
                name="visit_outcome_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(outcome__isnull=True, checked_out_at__isnull=True)
                | models.Q(outcome__isnull=False, checked_out_at__isnull=False),
                name="visit_outcome_iff_checked_out",
            ),
            # Open: no actor. Closed: either a person or the system, never both, never neither.
            models.CheckConstraint(
                condition=models.Q(
                    checked_out_at__isnull=True,
                    checked_out_by__isnull=True,
                    checked_out_by_system=False,
                )
                | models.Q(
                    checked_out_at__isnull=False,
                    checked_out_by__isnull=False,
                    checked_out_by_system=False,
                )
                | models.Q(
                    checked_out_at__isnull=False,
                    checked_out_by__isnull=True,
                    checked_out_by_system=True,
                ),
                name="visit_checked_out_by_one_actor",
            ),
            # Total time is null exactly for open visits and for "left before the interview".
            models.CheckConstraint(
                condition=models.Q(total_interview_time__isnull=True)
                & (models.Q(outcome__isnull=True) | models.Q(outcome="left_before_interview"))
                | models.Q(total_interview_time__isnull=False)
                & models.Q(outcome__isnull=False)
                & ~models.Q(outcome="left_before_interview"),
                name="visit_total_time_matches_outcome",
            ),
        ]
        indexes = [
            models.Index(
                fields=["candidate", "-checked_in_at"], name="visit_candidate_checkin_idx"
            ),
            models.Index(fields=["checked_in_at"], name="visit_checkin_idx"),
            models.Index(
                fields=["interviewer", "checked_in_at"], name="visit_interviewer_checkin_idx"
            ),
            models.Index(
                fields=["checked_in_at"],
                condition=models.Q(checked_out_at__isnull=True),
                name="visit_open_checkin_idx",
            ),
            # The worker's due-visit query.
            models.Index(
                fields=["limit_at"],
                condition=models.Q(checked_out_at__isnull=True)
                & models.Q(interview_started_at__isnull=False),
                name="visit_due_limit_idx",
            ),
            models.Index(fields=["outcome"], name="visit_outcome_idx"),  # history filter (005)
        ]

    @property
    def status(self):
        if self.checked_out_at is not None:
            return "checked_out"
        if self.interview_started_at is not None:
            return "in_interview"
        return "waiting"
