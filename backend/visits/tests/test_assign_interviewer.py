import pytest
from django.test import Client
from django.utils import timezone

from accounts.models import Account
from checkout.services import checkout_visit
from visits.models import Candidate, Visit

pytestmark = pytest.mark.django_db


def make(email, role, **extra):
    account = Account.objects.create_account(email, email.split("@")[0], role, "pass1234")
    if extra:
        Account.objects.filter(pk=account.pk).update(**extra)
    return account


def client_for(account):
    client = Client()
    client.force_login(account)
    session = client.session
    session["last_activity"] = 9999999999
    session.save()
    return client


@pytest.fixture
def ta():
    return make("ta@example.com", "ta")


@pytest.fixture
def visit(ta):
    candidate = Candidate.objects.create(email="ann@example.com")
    return Visit.objects.create(
        candidate=candidate,
        candidate_name="Ann",
        candidate_phone="555",
        role="Engineer",
        checked_in_by=ta,
    )


def assign(client, visit_id, interviewer_id):
    return client.patch(
        f"/api/visits/{visit_id}/interviewer",
        {"interviewer_id": interviewer_id},
        content_type="application/json",
    )


def test_record_then_replace_keeps_exactly_one_interviewer(ta, visit):
    first, second = make("one@example.com", "interviewer"), make("two@example.com", "interviewer")
    client = client_for(ta)

    response = assign(client, visit.pk, first.pk)
    assert response.status_code == 200
    assert response.json()["interviewer"] == {"id": first.pk, "name": "one"}
    assert response.json()["status"] == "waiting"

    assert assign(client, visit.pk, second.pk).json()["interviewer"]["id"] == second.pk
    visit.refresh_from_db()
    assert visit.interviewer_id == second.pk


@pytest.mark.parametrize("kind", ["inactive", "ta", "admin", "missing"])
def test_only_an_active_interviewer_can_be_recorded(ta, visit, kind):
    ids = {
        "inactive": make("off@example.com", "interviewer", is_active=False).pk,
        "ta": make("ta2@example.com", "ta").pk,
        "admin": make("boss@example.com", "admin").pk,
        "missing": 999999,
    }
    response = assign(client_for(ta), visit.pk, ids[kind])
    assert response.status_code == 400
    assert "interviewer_id" in response.json()["errors"]
    visit.refresh_from_db()
    assert visit.interviewer_id is None


def test_interviewer_id_is_required(ta, visit):
    response = client_for(ta).patch(
        f"/api/visits/{visit.pk}/interviewer", {}, content_type="application/json"
    )
    assert response.status_code == 400


def test_interviewer_is_locked_once_the_interview_has_started(ta, visit):
    first, second = make("one@example.com", "interviewer"), make("two@example.com", "interviewer")
    Visit.objects.filter(pk=visit.pk).update(interviewer=first, interview_started_at=timezone.now())

    response = assign(client_for(ta), visit.pk, second.pk)
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "The interviewer cannot be changed after the interview has started."
    )
    visit.refresh_from_db()
    assert visit.interviewer_id == first.pk


def test_interviewer_is_locked_after_checkout(ta, visit):
    iv = make("one@example.com", "interviewer")
    checkout_visit(visit.pk, by_account=ta)
    assert assign(client_for(ta), visit.pk, iv.pk).status_code == 409


def test_unknown_visit_is_404(ta):
    iv = make("one@example.com", "interviewer")
    assert assign(client_for(ta), 999999, iv.pk).status_code == 404


def test_interviewers_cannot_assign(visit):
    iv = make("one@example.com", "interviewer")
    assert assign(client_for(iv), visit.pk, iv.pk).status_code == 403


def test_check_in_can_record_an_interviewer_straight_away(ta):
    iv = make("one@example.com", "interviewer")
    client = client_for(ta)
    body = {"email": "bo@example.com", "name": "Bo", "phone": "1", "role": "QA"}

    ok = client.post(
        "/api/visits", {**body, "interviewer_id": iv.pk}, content_type="application/json"
    )
    assert ok.status_code == 201
    assert ok.json()["interviewer"]["id"] == iv.pk

    bad = client.post(
        "/api/visits",
        {**body, "email": "cy@example.com", "interviewer_id": 999999},
        content_type="application/json",
    )
    assert bad.status_code == 400
    assert not Candidate.objects.filter(email="cy@example.com").exists()
