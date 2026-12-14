import datetime as dt

from django.contrib.auth.backends import ModelBackend
from django.db import transaction
from django.utils import timezone

from .models import Account

MAX_FAILURES = 5
LOCK_FOR = dt.timedelta(minutes=15)


class LockoutBackend(ModelBackend):
    """Email + password sign-in with a 15-minute lock after 5 wrong passwords.

    A failed sign-in returns None. If the account was locked, `request.login_locked` is set
    so the endpoint can tell "locked" apart from "invalid credentials".
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = (username or "").strip().lower()
        if not email or password is None:
            return None

        with transaction.atomic():
            account = Account.objects.select_for_update().filter(email=email).first()
            if account is None or not account.is_active:
                Account().set_password(password)  # same cost as a real check
                return None

            now = timezone.now()
            if account.locked_until and now < account.locked_until:
                if request is not None:
                    request.login_locked = True
                return None

            if account.check_password(password):
                account.failed_login_count = 0
                account.locked_until = None
                account.save(update_fields=["failed_login_count", "locked_until"])
                return account

            account.failed_login_count += 1
            if account.failed_login_count >= MAX_FAILURES:
                account.locked_until = now + LOCK_FOR
                account.failed_login_count = 0
            account.save(update_fields=["failed_login_count", "locked_until"])
            return None
