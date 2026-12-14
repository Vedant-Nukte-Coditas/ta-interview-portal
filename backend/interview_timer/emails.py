import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

SUBJECT = "Your interview time has been extended"


def send_reminder(visit, number) -> bool:
    """Email the candidate. True when the SMTP server accepted it, False on any failure."""
    try:
        body = render_to_string(
            "emails/reminder.txt",
            {"candidate_name": visit.candidate_name, "role": visit.role, "number": number},
        )
        sent = send_mail(
            SUBJECT, body, settings.DEFAULT_FROM_EMAIL, [visit.candidate.email], fail_silently=False
        )
        return sent == 1
    except Exception:
        logger.exception("Reminder %s for visit %s was not sent", number, visit.pk)
        return False
