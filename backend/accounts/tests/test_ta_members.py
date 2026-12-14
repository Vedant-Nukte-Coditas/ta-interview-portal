import pytest
from django.test import Client

from accounts.models import Account

pytestmark = pytest.mark.django_db

BASE = "/api/ta-members"


def client_for(account):
    client = Client()
    client.force_login(account)
    session = client.session
    session["last_activity"] = 9999999999
    session.save()
    return client


def make(email, role, password="pass1234"):
    return Account.objects.create_account(email, email.split("@")[0], role, password)


@pytest.fixture
def admin():
    return client_for(make("admin@example.com", "admin"))


def post(client, path, body=None):
    return client.post(f"{BASE}{path}", body or {}, content_type="application/json")


def test_only_admins_can_use_ta_member_endpoints():
    for role in ("ta", "interviewer"):
        client = client_for(make(f"{role}@example.com", role))
        assert client.get(BASE).status_code == 403
        assert post(client, "", {"name": "X", "email": "x@example.com"}).status_code == 403
        assert post(client, "/1/deactivate").status_code == 403


def test_admin_adds_lists_deactivates_and_reactivates(admin, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        created = post(admin, "", {"name": "Zed", "email": "Zed@Example.com"})
    assert created.status_code == 201
    body = created.json()
    assert body["email"] == "zed@example.com"
    assert body["is_active"] and not body["has_password"]

    assert [m["name"] for m in admin.get(BASE).json()] == ["Zed"]  # admins are not listed
    assert post(admin, f"/{body['id']}/deactivate").json()["is_active"] is False
    assert post(admin, f"/{body['id']}/deactivate").status_code == 200  # again is fine
    assert post(admin, f"/{body['id']}/reactivate").json()["is_active"] is True


@pytest.mark.parametrize("role", ["admin", "ta", "interviewer"])
def test_email_of_any_existing_account_is_a_conflict(admin, role):
    make("taken@example.com", role)
    response = post(admin, "", {"name": "Dup", "email": "TAKEN@example.com"})
    assert response.status_code == 409
    assert response.json()["code"] == "email_taken"


def test_invalid_input_is_400(admin):
    assert post(admin, "", {"name": " ", "email": "a@example.com"}).status_code == 400
    response = post(admin, "", {"name": "A", "email": "not-an-email"})
    assert response.status_code == 400
    assert "email" in response.json()["errors"]


def test_deactivate_refuses_admins_and_interviewers(admin):
    for email, role in (("boss@example.com", "admin"), ("iv@example.com", "interviewer")):
        target = make(email, role)
        assert post(admin, f"/{target.pk}/deactivate").status_code == 404
        assert post(admin, f"/{target.pk}/reactivate").status_code == 404
