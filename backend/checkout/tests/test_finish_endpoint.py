from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Account
from visits.models import Visit

pytestmark = pytest.mark.django_db


def finish(client, visit_id):
    return client.post(f"/api/visits/{visit_id}/finish")


def start(visit, ago=timedelta(hours=1)):
    started = timezone.now() - ago
    Visit.objects.filter(pk=visit.pk).update(
        interview_started_at=started, limit_at=started + timedelta(hours=2)
    )


def test_interviewer_finishes_their_own_interview(make_visit, interviewer, client_for):
    visit = make_visit()
    start(visit)

    response = finish(client_for(interviewer), visit.pk)

    assert response.status_code == 200
    body = response.json()
    assert body["checked_out_by"] == {"id": interviewer.pk, "name": "Ivy"}
    assert body["outcome"] == "finished_within_limit"
    assert body["total_interview_time"].startswith("P0DT01H00M")  # Django's ISO 8601 duration


def test_response_never_carries_the_candidates_email_or_phone(make_visit, interviewer, client_for):
    visit = make_visit()
    start(visit)

    response = finish(client_for(interviewer), visit.pk)

    text = response.content.decode().lower()
    assert "cand1@example.com" not in text
    assert "555-0100" not in text
    assert not {key for key in response.json() if "email" in key or "phone" in key}


def test_another_interviewers_visit_is_403_whatever_its_state(make_visit, client_for):
    other = Account.objects.create_account("other@example.com", "Other", "interviewer", "pass1234")
    waiting, started, closed = make_visit(), make_visit(), make_visit()
    start(started)
    Visit.objects.filter(pk=closed.pk).update(
        checked_out_at=timezone.now(),
        outcome="left_before_interview",
        checked_out_by=closed.checked_in_by,
    )
    for visit in (waiting, started, closed):
        assert finish(client_for(other), visit.pk).status_code == 403


def test_own_waiting_visit_is_403(make_visit, interviewer, client_for):
    assert finish(client_for(interviewer), make_visit().pk).status_code == 403


def test_own_closed_visit_is_409_and_unchanged(make_visit, interviewer, ta, client_for):
    visit = make_visit()
    Visit.objects.filter(pk=visit.pk).update(
        checked_out_at=timezone.now(), outcome="left_before_interview", checked_out_by=ta
    )

    response = finish(client_for(interviewer), visit.pk)

    assert response.status_code == 409
    assert Visit.objects.get(pk=visit.pk).checked_out_by_id == ta.pk


def test_ta_members_and_admins_use_checkout_not_finish(make_visit, ta, client_for):
    visit = make_visit()
    start(visit)
    admin = Account.objects.create_account("boss@example.com", "Boss", "admin", "pass1234")
    assert finish(client_for(ta), visit.pk).status_code == 403
    assert finish(client_for(admin), visit.pk).status_code == 403


def test_unknown_visit_is_404(interviewer, client_for):
    assert finish(client_for(interviewer), 999999).status_code == 404
