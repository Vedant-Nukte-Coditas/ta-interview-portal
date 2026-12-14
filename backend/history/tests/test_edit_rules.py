import pytest

from accounts.models import Account
from visits.models import Visit

pytestmark = pytest.mark.django_db

NON_EDITABLE = {
    "candidate_email": "other@example.com",
    "checked_in_at": "2020-01-01T00:00:00Z",
    "checked_in_by": 1,
    "interview_started_at": "2020-01-01T00:00:00Z",
    "limit_at": "2020-01-01T00:00:00Z",
    "extensions_used": 2,
    "checked_out_at": "2020-01-01T00:00:00Z",
    "checked_out_by": 1,
    "checked_out_by_system": True,
    "outcome": "left_before_interview",
    "total_interview_time": 5,
}


def patch(client, visit_id, body):
    return client.patch(f"/api/visits/{visit_id}", body, content_type="application/json")


def snapshot(visit):
    return Visit.objects.filter(pk=visit.pk).values().get()


@pytest.mark.parametrize("field", list(NON_EDITABLE))
def test_a_non_editable_field_rejects_the_whole_request(field, finished, ta, client_for):
    visit = finished()
    before = snapshot(visit)

    response = patch(client_for(ta), visit.pk, {"role": "New role", field: NON_EDITABLE[field]})

    assert response.status_code == 400
    assert snapshot(visit) == before  # nothing saved, not even the editable role


@pytest.mark.parametrize("body", [{}, {"surprise": 1}, {"candidate_name": "  "}, {"role": ""}])
def test_unknown_keys_empty_bodies_and_blank_strings_are_400(body, finished, ta, client_for):
    visit = finished()
    before = snapshot(visit)
    assert patch(client_for(ta), visit.pk, body).status_code == 400
    assert snapshot(visit) == before


@pytest.mark.parametrize("state", ["waiting", "in_interview"])
def test_visits_that_are_not_checked_out_cannot_be_edited(state, make_visit, ta, client_for):
    from datetime import timedelta

    visit = make_visit(started_ago=timedelta(hours=1) if state == "in_interview" else None)
    response = patch(client_for(ta), visit.pk, {"role": "New"})
    assert response.status_code == 409
    assert Visit.objects.get(pk=visit.pk).role == "Engineer"


def test_unknown_visit_is_404(ta, client_for):
    assert patch(client_for(ta), 999999, {"role": "New"}).status_code == 404


def test_the_interviewer_must_be_an_active_interviewer(finished, ta, interviewer, client_for):
    visit = finished()
    off = Account.objects.create_account("off@example.com", "Off", "interviewer", "pass1234")
    Account.objects.filter(pk=off.pk).update(is_active=False)
    client = client_for(ta)

    for bad in (None, off.pk, ta.pk, 999999):
        response = patch(client, visit.pk, {"interviewer_id": bad})
        assert response.status_code == 400, bad
    assert Visit.objects.get(pk=visit.pk).interviewer_id == interviewer.pk


def test_a_valid_edit_changes_only_that_visit(finished, ta, client_for):
    first, second = finished(), finished()
    second_candidate = first.candidate
    Visit.objects.filter(pk=second.pk).update(candidate=second_candidate)  # same candidate
    untouched = snapshot(second)
    new_interviewer = Account.objects.create_account(
        "n@example.com", "Nia", "interviewer", "pass1234"
    )

    response = patch(
        client_for(ta),
        first.pk,
        {
            "candidate_name": " Ann B ",
            "candidate_phone": "555-9",
            "interviewer_id": new_interviewer.pk,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert (body["candidate_name"], body["candidate_phone"]) == ("Ann B", "555-9")
    assert body["interviewer"]["id"] == new_interviewer.pk
    assert body["outcome"] == first.outcome  # untouched
    assert snapshot(second) == untouched
