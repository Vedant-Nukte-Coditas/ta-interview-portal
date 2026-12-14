from datetime import timedelta

import pytest
from django.test import Client

from accounts.models import Account
from visits.models import Visit

pytestmark = pytest.mark.django_db

PAST = "/api/me/past-visits"
ROW_KEYS = {
    "id",
    "candidate_name",
    "role",
    "checked_in_at",
    "interview_started_at",
    "checked_out_at",
    "extensions_used",
    "outcome",
    "total_interview_time_seconds",
}


@pytest.fixture
def world(finished, make_visit, interviewer):
    other = Account.objects.create_account("b@example.com", "Bea", "interviewer", "pass1234")
    older = finished(checked_in_ago=timedelta(days=2))
    newer = finished(checked_in_ago=timedelta(days=1))
    left = finished(started=False)  # assigned to the interviewer but never interviewed
    theirs = finished()
    Visit.objects.filter(pk=theirs.pk).update(interviewer=other)
    still_open = make_visit()
    return {"older": older, "newer": newer, "left": left, "theirs": theirs, "open": still_open}


def test_interviewer_sees_only_their_own_interviewed_visits_newest_first(
    world, interviewer, client_for
):
    response = client_for(interviewer).get(PAST)

    assert response.status_code == 200
    body = response.json()
    assert [v["id"] for v in body["items"]] == [world["newer"].pk, world["older"].pk]
    assert (body["total"], body["page"], body["page_size"]) == (2, 1, 50)


def test_rows_have_exactly_the_allowed_keys_and_no_contact_data(world, interviewer, client_for):
    response = client_for(interviewer).get(PAST)

    assert {key for row in response.json()["items"] for key in row} == ROW_KEYS
    text = response.content.decode().lower()
    assert "@example.com" not in text  # the seeded candidates' emails are cand<n>@example.com
    assert "555-0100" not in text
    for forbidden in ("candidate_email", "candidate_phone", "reminders"):
        assert forbidden not in text


def test_date_range_narrows_the_list(world, interviewer, client_for):
    day = (world["newer"].checked_in_at).date().isoformat()
    body = client_for(interviewer).get(PAST, {"from": day, "to": day}).json()
    assert [v["id"] for v in body["items"]] == [world["newer"].pk]


def test_the_other_roles_and_routes_are_closed_to_the_wrong_people(
    world, ta, interviewer, client_for
):
    visit = world["newer"]
    interviewer_client = client_for(interviewer)
    for url in (
        "/api/visits/history",
        f"/api/candidates/{visit.candidate.email}/visits",
        f"/api/interviewers/{interviewer.pk}/visits",
    ):
        assert interviewer_client.get(url).status_code == 403
    patch = interviewer_client.patch(
        f"/api/visits/{visit.pk}", {"role": "X"}, content_type="application/json"
    )
    assert patch.status_code == 403

    assert client_for(ta).get(PAST).status_code == 403
    assert Client().get(PAST).status_code == 401
