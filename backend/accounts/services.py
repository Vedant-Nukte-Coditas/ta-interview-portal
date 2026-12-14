from django.db import IntegrityError, transaction
from django.db.models import F

from . import emails
from .errors import ApiError
from .models import Account, Role


def _send_link(account, template, subject):
    """Cancel earlier links (bump link_version) and email a new one after commit."""
    if not account.is_active:
        return
    Account.objects.filter(pk=account.pk).update(link_version=F("link_version") + 1)
    account.refresh_from_db(fields=["link_version"])
    transaction.on_commit(lambda: emails.send_link_email(account, template, subject))


def send_invite(account):
    _send_link(account, "emails/invite.txt", "Set your TA Interview Portal password")


def send_reset(account):
    _send_link(account, "emails/reset.txt", "Reset your TA Interview Portal password")


def create_account(email, name, role):
    """Create an active account with no password and send the invite."""
    try:
        with transaction.atomic():
            account = Account.objects.create_account(email, name, role)
    except IntegrityError:
        raise ApiError(409, "This email already belongs to an account.", "email_taken") from None
    send_invite(account)
    return account


def set_active(account, active):
    if account.role == Role.ADMIN:
        raise ApiError(404, "Account not found.", "not_found")
    account.is_active = active
    account.save(update_fields=["is_active"])
    return account
