from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Account
from visits.models import Visit

pytestmark = pytest.mark.django_db

URL = "/api/live-view"
WAITING_KEYS = {"id", "candidate_name", "role", "checked_in_at"}
IN_INTERVIEW_KEYS = WAITING_KEYS | {"interview_started_at", "limit_at", "extensions_used"}


@pytest.fixture
def world(make_visit, interviewer):
    """Interviewer A has a waiting and an in-interview visit; interviewer B has one waiting."""
    other = Account.objects.create_account("b@example.com", "Bea", "interviewer", "pass1234")
    mine_waiting, mine_started, theirs = make_visit(), make_visit(), make_visit()
    Visit.objects.filter(pk=theirs.pk).update(interviewer=other)
    limit = timezone.now() + timedelta(minutes=30)
    Visit.objects.filter(pk=mine_started.pk).update(
        interview_started_at=limit - timedelta(hours=2), limit_at=limit
    )
    return {"waiting": mine_waiting, "started": mine_started, "theirs": theirs}


def test_interviewer_sees_only_their_own_visits(world, interviewer, client_for):
    response = client_for(interviewer).get(URL, HTTP_X_BACKGROUND_POLL="1")

    assert response.status_code == 200
    body = response.json()
    assert [v["id"] for v in body["waiting"]] == [world["waiting"].pk]
    assert [v["id"] for v in body["in_interview"]] == [world["started"].pk]


def test_interviewer_entries_have_exactly_the_allowed_keys(world, interviewer, client_for):
    body = client_for(interviewer).get(URL).json()
    assert set(body) == {"server_now", "waiting", "in_interview"}
    assert set(body["waiting"][0]) == WAITING_KEYS
    assert set(body["in_interview"][0]) == IN_INTERVIEW_KEYS


def test_candidate_email_and_phone_never_appear_in_the_interviewer_response(
    world, interviewer, client_for
):
    text = client_for(interviewer).get(URL).content.decode().lower()

    for visit in (world["waiting"], world["started"]):
        assert visit.candidate.email not in text
    assert "555-0100" not in text
    for forbidden in (
        "candidate_email",
        "candidate_phone",
        "checked_in_by",
        "reminder_not_delivered",
    ):
        assert forbidden not in text


def test_ta_sees_the_same_visits_with_email_and_phone(world, ta, client_for):
    body = client_for(ta).get(URL).json()

    ids = {v["id"] for v in body["waiting"]} | {v["id"] for v in body["in_interview"]}
    assert ids == {v.pk for v in world.values()}
    assert all(v["candidate_email"] and v["candidate_phone"] for v in body["waiting"])
