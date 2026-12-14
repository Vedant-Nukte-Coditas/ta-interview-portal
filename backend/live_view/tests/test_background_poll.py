from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

pytestmark = pytest.mark.django_db

URL = "/api/live-view"


def client_active_at(account, last_activity, client_for):
    client = client_for(account)
    session = client.session
    session["last_activity"] = int(last_activity.timestamp())
    session.save()
    return client


def test_a_poll_does_not_count_as_activity(ta, client_for):
    last = timezone.now() - timedelta(minutes=30)
    client = client_active_at(ta, last, client_for)

    assert client.get(URL, HTTP_X_BACKGROUND_POLL="1").status_code == 200

    assert client.session["last_activity"] == int(last.timestamp())


def test_a_normal_request_does_count_as_activity(ta, client_for):
    last = timezone.now() - timedelta(minutes=30)
    client = client_active_at(ta, last, client_for)

    assert client.get(URL).status_code == 200

    assert client.session["last_activity"] > int(last.timestamp())


def test_a_poll_after_two_idle_hours_is_401(ta, client_for):
    client = client_active_at(ta, timezone.now() - timedelta(hours=3), client_for)
    assert client.get(URL, HTTP_X_BACKGROUND_POLL="1").status_code == 401


def test_signed_out_is_401():
    assert Client().get(URL).status_code == 401
