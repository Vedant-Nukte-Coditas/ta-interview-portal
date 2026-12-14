from django.db import models


class Reminder(models.Model):
    """One reminder per extension. Created as failed; set to sent once the email is accepted.

    A row that stays failed means "not delivered": the live view flags the visit so the TA team
    can tell the candidate in person. Failed reminders are never retried.
    """

    class Status(models.TextChoices):
        SENT = "sent"
        FAILED = "failed"

    visit = models.ForeignKey("visits.Visit", on_delete=models.PROTECT, related_name="reminders")
    number = models.SmallIntegerField()  # 1 or 2: the visit's extensions_used after this extension
    attempted_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["visit", "number"], name="reminder_one_per_extension"),
            models.CheckConstraint(
                condition=models.Q(number__in=[1, 2]), name="reminder_number_1_or_2"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["sent", "failed"]), name="reminder_status_valid"
            ),
        ]
