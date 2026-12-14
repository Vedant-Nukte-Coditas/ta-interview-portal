import datetime as dt
from unittest import mock
from urllib.parse import parse_qs, urlparse

import pytest
from django.core import mail
from django.test import Client
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from accounts import services
from accounts.models import Account
from accounts.tokens import link_token_generator

pytestmark = pytest.mark.django_db

URL = "/api/auth/password-set"
GOOD = "newpass123"


@pytest.fixture
def invited(django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        return services.create_account("new@example.com", "New", "ta")


def link_for(account):
    account.refresh_from_db()
    uid = urlsafe_base64_encode(force_bytes(account.pk))
    return uid, link_token_generator.make_token(account)


def set_password(uid, token, password=GOOD):
    return Client().post(
        URL,
        {"uid": uid, "token": token, "new_password": password},
        content_type="application/json",
    )


def test_valid_link_sets_password_once(invited):
    uid, token = link_for(invited)
    assert set_password(uid, token).status_code == 200
    invited.refresh_from_db()
    assert invited.check_password(GOOD)
    second = set_password(uid, token, "another123")
    assert second.status_code == 400
    assert second.json()["code"] == "invalid_link"


def test_link_older_than_24_hours_is_refused(invited):
    uid, token = link_for(invited)
    later = dt.datetime.now() + dt.timedelta(hours=24, seconds=5)
    with mock.patch.object(link_token_generator, "_now", return_value=later):
        response = set_password(uid, token)
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_link"


def test_sending_a_new_invite_cancels_the_earlier_link(invited, django_capture_on_commit_callbacks):
    old_uid, old_token = link_for(invited)
    with django_capture_on_commit_callbacks(execute=True):
        services.send_invite(invited)
    assert set_password(old_uid, old_token).json()["code"] == "invalid_link"
    new_uid, new_token = link_for(invited)
    assert set_password(new_uid, new_token).status_code == 200


def test_changing_the_email_cancels_the_link(invited):
    uid, token = link_for(invited)
    Account.objects.filter(pk=invited.pk).update(email="changed@example.com")
    assert set_password(uid, token).json()["code"] == "invalid_link"


def test_inactive_account_link_is_refused(invited):
    uid, token = link_for(invited)
    Account.objects.filter(pk=invited.pk).update(is_active=False)
    assert set_password(uid, token).json()["code"] == "invalid_link"


@pytest.mark.parametrize("weak", ["short1", "onlyletters", "12345678"])
def test_weak_passwords_are_refused_and_do_not_use_the_link(invited, weak):
    uid, token = link_for(invited)
    response = set_password(uid, token, weak)
    assert response.status_code == 400
    assert response.json()["code"] == "password_rules"
    assert response.json()["errors"]["new_password"]
    assert set_password(uid, token).status_code == 200  # link still works


def test_bad_uid_or_token_is_refused(invited):
    uid, _ = link_for(invited)
    assert set_password(uid, "nope").json()["code"] == "invalid_link"
    assert set_password("!!", "nope").json()["code"] == "invalid_link"


def test_link_in_the_email_works_as_sent(invited):
    # Regression: Django auto-escaped "&" to "&amp;" in the plain-text email, breaking the link.
    body = mail.outbox[-1].body
    url = next(line for line in body.splitlines() if "set-password?" in line)
    assert "&amp;" not in url
    query = parse_qs(urlparse(url).query)
    assert set_password(query["uid"][0], query["token"][0]).status_code == 200


def test_setting_a_password_clears_the_lockout(invited):
    Account.objects.filter(pk=invited.pk).update(
        failed_login_count=3, locked_until=dt.datetime(2099, 1, 1, tzinfo=dt.UTC)
    )
    uid, token = link_for(invited)
    assert set_password(uid, token).status_code == 200
    invited.refresh_from_db()
    assert invited.failed_login_count == 0
    assert invited.locked_until is None
