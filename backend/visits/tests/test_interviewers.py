import pytest
from django.core import mail
from django.test import Client

from accounts.models import Account

pytestmark = pytest.mark.django_db

BASE = "/api/interviewers"


def client_for(account):
    client = Client()
    client.force_login(account)
    session = client.session
    session["last_activity"] = 9999999999
    session.save()
    return client


def make(email, role, password="pass1234"):
    return Account.objects.create_account(email, email.split("@")[0], role, password)


def send(client, method, url, body=None):
    return getattr(client, method)(url, body or {}, content_type="application/json")


@pytest.fixture(params=["ta", "admin"])
def staff(request):
    return client_for(make(f"{request.param}@example.com", request.param))


def test_interviewers_cannot_use_the_interviewer_endpoints():
    client = client_for(make("iv@example.com", "interviewer"))
    assert client.get(BASE).status_code == 403
    assert send(client, "post", BASE, {"name": "X", "email": "x@example.com"}).status_code == 403
    assert send(client, "patch", f"{BASE}/1", {"name": "X"}).status_code == 403
    assert send(client, "post", f"{BASE}/1/deactivate").status_code == 403


def test_add_creates_an_account_and_sends_an_invite(staff, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        response = send(staff, "post", BASE, {"name": " Ivy ", "email": "Ivy@Example.com"})
    assert response.status_code == 201
    body = response.json()
    assert (body["name"], body["email"]) == ("Ivy", "ivy@example.com")
    assert body["is_active"] and not body["has_password"]
    assert Account.objects.get(pk=body["id"]).role == "interviewer"
    assert [m.to for m in mail.outbox] == [["ivy@example.com"]]


@pytest.mark.parametrize("role", ["admin", "ta", "interviewer"])
def test_email_of_any_account_is_a_conflict(staff, role):
    make("taken@example.com", role)
    response = send(staff, "post", BASE, {"name": "Dup", "email": "TAKEN@example.com"})
    assert response.status_code == 409
    assert response.json()["code"] == "email_taken"


def test_edit_name_and_email(staff, django_capture_on_commit_callbacks):
    target = make("old@example.com", "interviewer", password=None)  # invite still pending
    with django_capture_on_commit_callbacks(execute=True):
        response = send(staff, "patch", f"{BASE}/{target.pk}", {"email": "New@Example.com"})
    assert response.status_code == 200
    assert response.json()["email"] == "new@example.com"
    assert [m.to for m in mail.outbox] == [["new@example.com"]]  # new invite to the new address


def test_edit_email_of_an_interviewer_with_a_password_sends_no_invite(
    staff, django_capture_on_commit_callbacks
):
    target = make("old@example.com", "interviewer")
    with django_capture_on_commit_callbacks(execute=True):
        response = send(
            staff, "patch", f"{BASE}/{target.pk}", {"name": "Renamed", "email": "n@x.com"}
        )
    assert response.status_code == 200
    assert mail.outbox == []


def test_edit_conflicts_and_bad_input(staff):
    target = make("a@example.com", "interviewer")
    make("b@example.com", "ta")
    assert (
        send(staff, "patch", f"{BASE}/{target.pk}", {"email": "b@example.com"}).status_code == 409
    )
    assert send(staff, "patch", f"{BASE}/{target.pk}", {}).status_code == 400
    assert send(staff, "patch", f"{BASE}/{target.pk}", {"name": " "}).status_code == 400
    assert send(staff, "patch", f"{BASE}/{target.pk}", {"email": "nope"}).status_code == 400


def test_other_roles_are_not_found_here(staff):
    for email, role in (("ta2@example.com", "ta"), ("boss@example.com", "admin")):
        target = make(email, role)
        assert send(staff, "patch", f"{BASE}/{target.pk}", {"name": "X"}).status_code == 404
        assert send(staff, "post", f"{BASE}/{target.pk}/deactivate").status_code == 404
        assert send(staff, "post", f"{BASE}/{target.pk}/reactivate").status_code == 404


def test_deactivate_and_reactivate(staff):
    target = make("iv@example.com", "interviewer")
    interviewer = client_for(target)
    assert interviewer.get("/api/auth/me").status_code == 200

    assert send(staff, "post", f"{BASE}/{target.pk}/deactivate").json()["is_active"] is False
    assert send(staff, "post", f"{BASE}/{target.pk}/deactivate").status_code == 200  # idempotent
    assert interviewer.get("/api/auth/me").status_code == 401
    assert [i["id"] for i in staff.get(f"{BASE}?active=true").json()] == []
    assert [i["id"] for i in staff.get(f"{BASE}?active=false").json()] == [target.pk]

    assert send(staff, "post", f"{BASE}/{target.pk}/reactivate").json()["is_active"] is True
    assert [i["id"] for i in staff.get(f"{BASE}?active=true").json()] == [target.pk]
    assert [i["id"] for i in staff.get(BASE).json()] == [target.pk]
