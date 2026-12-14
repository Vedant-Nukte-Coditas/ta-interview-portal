from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import link_token_generator


def send_link_email(account, template, subject):
    """Email a set-password link built from the account's current link_version."""
    uid = urlsafe_base64_encode(force_bytes(account.pk))
    token = link_token_generator.make_token(account)
    link = f"{settings.PORTAL_BASE_URL}/set-password?uid={uid}&token={token}"
    body = render_to_string(template, {"name": account.name, "link": link})
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [account.email])
