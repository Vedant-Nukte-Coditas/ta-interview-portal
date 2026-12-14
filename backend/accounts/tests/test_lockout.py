import datetime as dt
from unittest import mock

import pytest
from django.test import Client

from accounts.models import Account

pytestmark = pytest.mark.django_db

URL = "/api/auth/login"
NOW = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.UTC)


@pytest.fixture
def account():
    return Account.objects.create_account("u@example.com", "U", "ta", password="pass1234")


def login(password, email="u@example.com", client=None):
    return (client or Client()).post(
        URL, {"email": email, "password": password}, content_type="application/json"
    )


def test_five_wrong_passwords_lock_the_account(account):
    for _ in range(5):
        assert login("wrong").json()["code"] == "invalid_credentials"
    response = login("pass1234")
    assert response.status_code == 401
    assert response.json()["code"] == "locked"


def test_lock_ends_after_fifteen_minutes(account):
    with mock.patch("django.utils.timezone.now", return_value=NOW):
        for _ in range(5):
            login("wrong")
        assert login("pass1234").json()["code"] == "locked"
    later = NOW + dt.timedelta(minutes=15, seconds=1)
    with mock.patch("django.utils.timezone.now", return_value=later):
        assert login("pass1234").status_code == 200


def test_successful_sign_in_resets_the_count(account):
    for _ in range(4):
        login("wrong")
    assert login("pass1234").status_code == 200
    for _ in range(4):
        login("wrong")
    assert login("pass1234").status_code == 200  # 4 + 4 wrong in total, never 5 in a row


def test_success_returns_account_and_starts_session(account):
    client = Client()
    response = login("pass1234", email="U@Example.com", client=client)  # email is case-insensitive
    assert response.status_code == 200
    assert response.json()["role"] == "ta"
    assert client.get("/api/auth/me").status_code == 200


def test_unknown_wrong_and_deactivated_look_the_same(account):
    deactivated = Account.objects.create_account(
        "off@example.com", "Off", "ta", password="pass1234"
    )
    Account.objects.filter(pk=deactivated.pk).update(is_active=False)

    unknown = login("pass1234", email="nobody@example.com")
    wrong = login("wrong")
    inactive = login("pass1234", email="off@example.com")

    assert unknown.status_code == wrong.status_code == inactive.status_code == 401
    assert unknown.json() == wrong.json() == inactive.json()
    assert unknown.json()["code"] == "invalid_credentials"
