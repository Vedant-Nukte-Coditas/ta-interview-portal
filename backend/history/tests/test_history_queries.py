from datetime import UTC, datetime, timedelta

import pytest
from django.test import override_settings

from accounts.models import Account
from visits.models import Candidate, Visit

pytestmark = pytest.mark.django_db

HISTORY = "/api/visits/history"


def ids(response):
    return [v["id"] for v in response.json()["items"]]


def check_in_at(visit, when):
    Visit.objects.filter(pk=visit.pk).update(checked_in_at=when)


def test_history_lists_only_closed_visits_newest_first(finished, make_visit, ta, client_for):
    old = finished(checked_in_ago=timedelta(days=3))
    new = finished(checked_in_ago=timedelta(days=1))
    make_visit()  # open: not history

    response = client_for(ta).get(HISTORY)

    assert response.status_code == 200
    assert ids(response) == [new.pk, old.pk]
    body = response.json()
    assert (body["total"], body["page"], body["page_size"]) == (2, 1, 50)
    row = body["items"][0]
    assert row["status"] == "checked_out"
    assert row["checked_out_by"] == {"id": ta.pk, "name": "Tess", "role": "ta"}
    assert row["reminders"] == [] and row["total_interview_time_seconds"] == 3600


def test_empty_result_has_the_documented_shape(ta, client_for):
    body = client_for(ta).get(HISTORY).json()
    assert body == {"items": [], "total": 0, "page": 1, "page_size": 50}


@override_settings(TIME_ZONE="Asia/Kolkata")
def test_dates_are_office_dates_and_inclusive_at_both_ends(finished, ta, client_for):
    visit = finished()
    check_in_at(visit, datetime(2026, 12, 13, 20, 0, tzinfo=UTC))  # 01:30 on the 14th in India
    client = client_for(ta)

    assert ids(client.get(HISTORY, {"from": "2026-12-14", "to": "2026-12-14"})) == [visit.pk]
    assert ids(client.get(HISTORY, {"from": "2026-12-13", "to": "2026-12-13"})) == []
    assert ids(client.get(HISTORY, {"from": "2026-12-14"})) == [visit.pk]
    assert ids(client.get(HISTORY, {"to": "2026-12-13"})) == []


def test_filters_combine_with_and(finished, ta, interviewer, client_for):
    match, other_role, left = finished(), finished(), finished(started=False)
    Visit.objects.filter(pk=other_role.pk).update(role="Designer")
    client = client_for(ta)

    assert ids(client.get(HISTORY, {"role": "ENGIN"})) == [left.pk, match.pk]  # newest first
    assert ids(client.get(HISTORY, {"role": "engin", "outcome": "finished_within_limit"})) == [
        match.pk
    ]
    assert ids(client.get(HISTORY, {"outcome": "left_before_interview"})) == [left.pk]
    assert ids(client.get(HISTORY, {"interviewer": interviewer.pk, "role": "design"})) == [
        other_role.pk
    ]
    assert ids(client.get(HISTORY, {"candidate": match.candidate.email.upper()})) == [match.pk]


def test_the_interviewer_filter_includes_deactivated_interviewers(
    finished, ta, interviewer, client_for
):
    visit = finished()
    Account.objects.filter(pk=interviewer.pk).update(is_active=False)
    assert ids(client_for(ta).get(HISTORY, {"interviewer": interviewer.pk})) == [visit.pk]


@pytest.mark.parametrize(
    "query",
    [
        {"from": "2026-12-14", "to": "2026-12-01"},
        {"from": "nope"},
        {"outcome": "bogus"},
        {"page": 0},
    ],
)
def test_bad_filters_are_400(query, ta, client_for):
    assert client_for(ta).get(HISTORY, query).status_code == 400


def test_candidate_history_includes_the_open_visit_newest_first(
    finished, make_visit, ta, client_for
):
    closed = finished(checked_in_ago=timedelta(days=2))
    open_visit = Visit.objects.create(
        candidate=closed.candidate,
        candidate_name="Cand",
        candidate_phone="1",
        role="R",
        checked_in_by=ta,
    )

    response = client_for(ta).get(f"/api/candidates/{closed.candidate.email.upper()}/visits")

    assert response.status_code == 200
    body = response.json()
    assert body["candidate_email"] == closed.candidate.email
    assert [v["id"] for v in body["items"]] == [open_visit.pk, closed.pk]
    assert client_for(ta).get("/api/candidates/nobody@example.com/visits").status_code == 404


def test_interviewer_history_excludes_visits_that_never_started(
    finished, ta, interviewer, client_for
):
    took = finished()
    finished(started=False)  # left before the interview, still assigned to the interviewer

    body = client_for(ta).get(f"/api/interviewers/{interviewer.pk}/visits").json()

    assert body["interviewer"] == {"id": interviewer.pk, "name": "Ivy", "is_active": True}
    assert [v["id"] for v in body["items"]] == [took.pk]


def test_interviewer_history_404_for_other_accounts(ta, client_for):
    assert client_for(ta).get(f"/api/interviewers/{ta.pk}/visits").status_code == 404
    assert client_for(ta).get("/api/interviewers/999999/visits").status_code == 404


def test_candidate_name_filter_matches_the_name(finished, ta, client_for):
    visit = finished()
    Visit.objects.filter(pk=visit.pk).update(candidate_name="Zelda Quinn")
    Candidate.objects.create(email="x@example.com")
    assert ids(client_for(ta).get(HISTORY, {"candidate": "zelda"})) == [visit.pk]
