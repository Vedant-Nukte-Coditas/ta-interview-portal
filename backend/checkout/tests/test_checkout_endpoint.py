from datetime import datetime, timedelta

import pytest
from django.test import Client

from accounts.models import Account

pytestmark = pytest.mark.django_db


def checkout(client, visit_id):
    return client.post(f"/api/visits/{visit_id}/checkout")


def test_ta_checks_out_a_waiting_visit(make_visit, ta, client_for):
    visit = make_visit()
    response = checkout(client_for(ta), visit.pk)

    assert response.status_code == 200
    body = response.json()
    assert body["outcome"] == "left_before_interview"
    assert body["checked_out_by"] == {"id": ta.pk, "name": "Tess"}
    assert body["checked_out_by_system"] is False
    assert body["total_interview_time"] is None


def test_admin_can_check_out_too(make_visit, client_for):
    admin = Account.objects.create_account("boss@example.com", "Boss", "admin", "pass1234")
    assert checkout(client_for(admin), make_visit().pk).status_code == 200


def test_second_checkout_is_a_409_and_changes_nothing(make_visit, ta, client_for):
    visit = make_visit()
    client = client_for(ta)
    first = checkout(client, visit.pk).json()

    response = checkout(client, visit.pk)

    assert response.status_code == 409
    assert response.json()["detail"] == "This visit is already checked out."
    visit.refresh_from_db()
    # the JSON encoder keeps milliseconds only
    assert abs(visit.checked_out_at - datetime.fromisoformat(first["checked_out_at"])) < timedelta(
        milliseconds=1
    )


def test_unknown_visit_is_404_interviewers_get_403_anonymous_401(
    make_visit, interviewer, ta, client_for
):
    assert checkout(client_for(ta), 999999).status_code == 404
    visit = make_visit()
    assert checkout(client_for(interviewer), visit.pk).status_code == 403
    assert checkout(Client(), visit.pk).status_code == 401
    visit.refresh_from_db()
    assert visit.checked_out_at is None
