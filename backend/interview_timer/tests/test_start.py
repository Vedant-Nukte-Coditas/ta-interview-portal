from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts.models import Account
from checkout.services import checkout_visit

pytestmark = pytest.mark.django_db


def start(client, visit_id):
    return client.post(f"/api/visits/{visit_id}/start")


def test_start_records_the_start_and_a_two_hour_limit(ta, make_visit, client_for):
    visit = make_visit()
    before = timezone.now()
    response = start(client_for(ta), visit.pk)
    after = timezone.now()

    assert response.status_code == 200
    visit.refresh_from_db()
    assert (
        before - timedelta(seconds=5) <= visit.interview_started_at <= after + timedelta(seconds=5)
    )
    assert visit.limit_at == visit.interview_started_at + timedelta(hours=2)
    assert visit.extensions_used == 0
    body = response.json()
    assert body["id"] == visit.pk
    assert body["extensions_used"] == 0
    assert body["limit_at"] > body["interview_started_at"]


def test_start_needs_an_interviewer(ta, make_visit, client_for):
    visit = make_visit(with_interviewer=False)
    response = start(client_for(ta), visit.pk)
    assert response.status_code == 409
    assert response.json()["detail"] == "Record an interviewer before starting the interview."
    visit.refresh_from_db()
    assert visit.interview_started_at is None


def test_second_start_is_refused_and_keeps_the_original_time(ta, make_visit, client_for):
    visit = make_visit()
    client = client_for(ta)
    assert start(client, visit.pk).status_code == 200
    visit.refresh_from_db()
    original = visit.interview_started_at

    response = start(client, visit.pk)
    assert response.status_code == 409
    assert response.json()["detail"] == "The interview has already started."
    visit.refresh_from_db()
    assert visit.interview_started_at == original


def test_checked_out_visit_cannot_be_started(ta, make_visit, client_for):
    visit = make_visit()
    checkout_visit(visit.pk, by_account=ta)
    response = start(client_for(ta), visit.pk)
    assert response.status_code == 409
    assert response.json()["detail"] == "The visit is already checked out."


def test_interviewer_deactivated_after_assignment_can_still_take_the_interview(
    ta, interviewer, make_visit, client_for
):
    visit = make_visit()
    Account.objects.filter(pk=interviewer.pk).update(is_active=False)
    assert start(client_for(ta), visit.pk).status_code == 200


def test_unknown_visit_is_404(ta, client_for):
    response = start(client_for(ta), 999999)
    assert response.status_code == 404
    assert response.json()["detail"] == "Visit not found."


def test_interviewers_cannot_start_and_anonymous_gets_401(interviewer, make_visit, client_for):
    visit = make_visit()
    assert start(client_for(interviewer), visit.pk).status_code == 403
    assert start(Client(), visit.pk).status_code == 401
