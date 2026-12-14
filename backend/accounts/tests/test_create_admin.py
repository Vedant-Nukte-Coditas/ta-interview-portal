import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import Account

pytestmark = pytest.mark.django_db


def run(monkeypatch, email, name, *passwords):
    """Feed the prompts: input() for email and name, getpass() for the password twice."""
    answers = iter([email, name])
    secrets = iter(passwords)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))
    monkeypatch.setattr(
        "accounts.management.commands.create_admin.getpass", lambda _prompt="": next(secrets)
    )
    call_command("create_admin")


def test_creates_admin_who_can_sign_in(monkeypatch):
    run(monkeypatch, "  Boss@Example.com ", "Boss", "goodpass1", "goodpass1")
    admin = Account.objects.get(email="boss@example.com")
    assert admin.role == "admin" and admin.is_active and admin.check_password("goodpass1")


@pytest.mark.parametrize(
    "email, name, passwords",
    [
        ("not-an-email", "Boss", ("goodpass1", "goodpass1")),
        ("boss@example.com", "  ", ("goodpass1", "goodpass1")),
        ("boss@example.com", "Boss", ("goodpass1", "different1")),
        ("boss@example.com", "Boss", ("short1", "short1")),
        ("boss@example.com", "Boss", ("lettersonly", "lettersonly")),
        ("boss@example.com", "Boss", ("12345678", "12345678")),
    ],
)
def test_refuses_bad_input_and_creates_nothing(monkeypatch, email, name, passwords):
    with pytest.raises(CommandError):
        run(monkeypatch, email, name, *passwords)
    assert not Account.objects.exists()


def test_refuses_existing_email(monkeypatch):
    Account.objects.create_account("boss@example.com", "Boss", "ta", "goodpass1")
    with pytest.raises(CommandError, match="already exists"):
        run(monkeypatch, "BOSS@example.com", "Other", "goodpass1", "goodpass1")
    assert Account.objects.get().role == "ta"
