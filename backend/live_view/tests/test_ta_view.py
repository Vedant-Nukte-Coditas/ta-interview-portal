from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Account
from checkout.services import checkout_visit
from interview_timer.models import Reminder
from visits.models import Visit

pytestmark = pytest.mark.django_db

URL = "/api/live-view"


def get(client):
    return client.get(URL, HTTP_X_BACKGROUND_POLL="1").json()


def check_in_ago(visit, minutes):
    Visit.objects.filter(pk=visit.pk).update(
        checked_in_at=timezone.now() - timedelta(minutes=minutes)
    )


def start(visit, limit_in_minutes):
    limit = timezone.now() + timedelta(minutes=limit_in_minutes)
    Visit.objects.filter(pk=visit.pk).update(
        interview_started_at=limit - timedelta(hours=2), limit_at=limit
    )


def test_nobody_on_site(ta, client_for):
    body = get(client_for(ta))
    assert body["waiting"] == [] and body["in_interview"] == []
    assert body["server_now"]


def test_open_visits_are_split_and_ordered(ta, make_visit, client_for):
    late, early = make_visit(), make_visit()
    check_in_ago(late, 5)
    check_in_ago(early, 50)
    soon, later = make_visit(), make_visit()
    start(later, 90)
    start(soon, 10)

    body = get(client_for(ta))

    assert [v["id"] for v in body["waiting"]] == [early.pk, late.pk]  # by check-in time
    assert [v["id"] for v in body["in_interview"]] == [soon.pk, later.pk]  # by limit
    first = body["waiting"][0]
    assert first["candidate_email"] == early.candidate.email
    assert first["candidate_phone"] == "555-0100"
    assert first["interviewer"] == {"id": early.interviewer_id, "name": "Ivy"}
    assert first["checked_in_by"] == {"id": ta.pk, "name": "Tess"}
    entry = body["in_interview"][0]
    assert entry["extensions_used"] == 0 and entry["reminder_not_delivered"] is False
    assert entry["limit_at"] and entry["interview_started_at"]


def test_waiting_visit_without_an_interviewer_has_a_null_interviewer(ta, make_visit, client_for):
    make_visit(with_interviewer=False)
    assert get(client_for(ta))["waiting"][0]["interviewer"] is None


def test_checked_out_visits_disappear(ta, make_visit, client_for):
    gone, stays = make_visit(), make_visit()
    checkout_visit(gone.pk, by_account=ta)

    body = get(client_for(ta))

    assert [v["id"] for v in body["waiting"]] == [stays.pk]
    assert body["in_interview"] == []


def test_failed_reminder_flag_shows_only_while_the_visit_is_open(ta, make_visit, client_for):
    flagged, delivered = make_visit(), make_visit()
    start(flagged, 5)
    start(delivered, 6)
    now = timezone.now()
    Reminder.objects.create(visit=flagged, number=1, attempted_at=now, status="failed")
    Reminder.objects.create(visit=delivered, number=1, attempted_at=now, status="sent")

    flags = {v["id"]: v["reminder_not_delivered"] for v in get(client_for(ta))["in_interview"]}
    assert flags == {flagged.pk: True, delivered.pk: False}

    checkout_visit(flagged.pk, by_account=ta)
    assert [v["id"] for v in get(client_for(ta))["in_interview"]] == [delivered.pk]


def test_admins_see_everything_too(make_visit, client_for):
    admin = Account.objects.create_account("boss@example.com", "Boss", "admin", "pass1234")
    visit = make_visit()
    assert [v["id"] for v in get(client_for(admin))["waiting"]] == [visit.pk]
