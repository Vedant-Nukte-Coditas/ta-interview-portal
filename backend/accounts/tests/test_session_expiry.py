import datetime as dt
from unittest import mock

import pytest
from django.test import Client, override_settings

from accounts.models import Account

pytestmark = pytest.mark.django_db

NOON = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.UTC)


def signed_in_client(last_activity):
    account = Account.objects.create_account("a@example.com", "A", "ta", password="pass1234")
    client = Client()
    client.force_login(account)
    session = client.session
    session["last_activity"] = int(last_activity.timestamp())
    session.save()
    return client, account


def get_me(client, now, **headers):
    with mock.patch("django.utils.timezone.now", return_value=now):
        return client.get("/api/auth/me", **headers)


def test_recent_activity_is_allowed():
    client, _ = signed_in_client(NOON - dt.timedelta(hours=1))
    assert get_me(client, NOON).status_code == 200


def test_idle_more_than_two_hours_ends_session():
    client, _ = signed_in_client(NOON - dt.timedelta(hours=2, minutes=1))
    assert get_me(client, NOON).status_code == 401


@override_settings(TIME_ZONE="UTC")
def test_session_from_before_office_midnight_ends_even_when_recent():
    now = dt.datetime(2026, 12, 14, 0, 30, tzinfo=dt.UTC)
    client, _ = signed_in_client(now - dt.timedelta(minutes=40))  # 23:50 the day before
    assert get_me(client, now).status_code == 401


def test_normal_request_updates_last_activity():
    client, _ = signed_in_client(NOON - dt.timedelta(minutes=30))
    assert get_me(client, NOON).status_code == 200
    assert client.session["last_activity"] == int(NOON.timestamp())


def test_background_poll_does_not_update_last_activity():
    last = NOON - dt.timedelta(minutes=30)
    client, _ = signed_in_client(last)
    assert get_me(client, NOON, HTTP_X_BACKGROUND_POLL="1").status_code == 200
    assert client.session["last_activity"] == int(last.timestamp())


def test_background_poll_still_gets_401_after_idle():
    client, _ = signed_in_client(NOON - dt.timedelta(hours=3))
    assert get_me(client, NOON, HTTP_X_BACKGROUND_POLL="1").status_code == 401


def test_deactivated_account_gets_401_on_next_request():
    client, account = signed_in_client(NOON - dt.timedelta(minutes=5))
    Account.objects.filter(pk=account.pk).update(is_active=False)
    assert get_me(client, NOON).status_code == 401
