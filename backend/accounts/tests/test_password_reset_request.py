import pytest
from django.core import mail
from django.test import Client
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from accounts import services
from accounts.models import Account
from accounts.tokens import link_token_generator

pytestmark = pytest.mark.django_db

RESET = "/api/auth/password-reset"


def post_json(client, url, body=None):
    return client.post(url, body or {}, content_type="application/json")


def make(email, role="ta", password="pass1234"):
    return Account.objects.create_account(email, email.split("@")[0], role, password)


def client_for(account):
    client = Client()
    client.force_login(account)
    session = client.session
    session["last_activity"] = 9999999999
    session.save()
    return client


def test_reset_request_looks_the_same_for_every_kind_of_email(
    django_capture_on_commit_callbacks,
):
    make("active@example.com")
    off = make("off@example.com")
    Account.objects.filter(pk=off.pk).update(is_active=False)

    responses = []
    for email in ("nobody@example.com", "off@example.com", "ACTIVE@example.com"):
        with django_capture_on_commit_callbacks(execute=True):
            responses.append(post_json(Client(), RESET, {"email": email}))

    assert {r.status_code for r in responses} == {200}
    assert responses[0].json() == responses[1].json() == responses[2].json()
    assert [m.to for m in mail.outbox] == [["active@example.com"]]


def test_reset_request_needs_a_valid_email():
    assert post_json(Client(), RESET, {}).status_code == 400
    assert post_json(Client(), RESET, {"email": "nope"}).status_code == 400


def test_setting_a_password_ends_every_existing_session(django_capture_on_commit_callbacks):
    account = make("user@example.com")
    first, second = client_for(account), client_for(account)
    assert first.get("/api/auth/me").status_code == 200

    with django_capture_on_commit_callbacks(execute=True):
        services.send_reset(account)
    account.refresh_from_db()
    uid = urlsafe_base64_encode(force_bytes(account.pk))
    body = {
        "uid": uid,
        "token": link_token_generator.make_token(account),
        "new_password": "fresh4567",
    }
    assert post_json(Client(), "/api/auth/password-set", body).status_code == 200

    assert first.get("/api/auth/me").status_code == 401
    assert second.get("/api/auth/me").status_code == 401


def test_admin_sends_a_reset_link(django_capture_on_commit_callbacks):
    admin = client_for(make("boss@example.com", "admin"))
    target = make("iv@example.com", "interviewer")
    with django_capture_on_commit_callbacks(execute=True):
        response = admin.post(f"/api/accounts/{target.pk}/send-reset")
    assert response.status_code == 204
    assert [m.to for m in mail.outbox] == [["iv@example.com"]]


def test_send_reset_permissions_and_conflicts():
    boss = make("boss@example.com", "admin")
    ta = make("ta@example.com", "ta")
    off = make("off@example.com")
    Account.objects.filter(pk=off.pk).update(is_active=False)

    assert client_for(ta).post(f"/api/accounts/{off.pk}/send-reset").status_code == 403
    assert client_for(boss).post(f"/api/accounts/{boss.pk}/send-reset").status_code == 404
    assert client_for(boss).post("/api/accounts/999999/send-reset").status_code == 404
    response = client_for(boss).post(f"/api/accounts/{off.pk}/send-reset")
    assert response.status_code == 409
    assert response.json()["code"] == "inactive"
