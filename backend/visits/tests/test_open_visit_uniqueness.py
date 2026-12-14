import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection
from django.test import Client

from accounts.models import Account
from checkout.services import checkout_visit
from visits.models import Candidate, Visit

URL = "/api/visits"


def ta_client(account):
    client = Client()
    client.force_login(account)
    session = client.session
    session["last_activity"] = 9999999999
    session.save()
    return client


def check_in(client, email="Ann@Example.com"):
    body = {"email": email, "name": "Ann", "phone": "555-0100", "role": "Engineer"}
    return client.post(URL, body, content_type="application/json")


@pytest.fixture
def ta():
    return Account.objects.create_account("ta@example.com", "Tess", "ta", "pass1234")


@pytest.mark.django_db
def test_second_check_in_for_the_same_email_is_refused_in_any_case(ta):
    client = ta_client(ta)
    first = check_in(client, "ann@example.com")
    assert first.status_code == 201
    assert first.json()["status"] == "waiting"

    second = check_in(client, "ANN@Example.COM")
    assert second.status_code == 409
    assert second.json()["detail"] == "This candidate is already on site."
    assert Visit.objects.filter(checked_out_at__isnull=True).count() == 1


@pytest.mark.django_db
def test_candidate_can_check_in_again_after_checkout(ta):
    client = ta_client(ta)
    assert check_in(client).status_code == 201
    checkout_visit(Visit.objects.get().pk, by_account=ta)

    assert check_in(client).status_code == 201
    assert Candidate.objects.count() == 1
    assert Visit.objects.filter(candidate__email="ann@example.com").count() == 2


@pytest.mark.django_db(transaction=True)
def test_two_simultaneous_check_ins_create_only_one_open_visit(ta):
    barrier = threading.Barrier(2)

    def attempt():
        client = ta_client(ta)
        barrier.wait()
        try:
            return check_in(client).status_code
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = sorted(f.result() for f in [pool.submit(attempt), pool.submit(attempt)])

    assert results == [201, 409]
    assert Visit.objects.filter(checked_out_at__isnull=True).count() == 1
