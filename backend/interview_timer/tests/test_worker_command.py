from datetime import timedelta

import pytest
from django.core import mail
from django.core.management import call_command

from interview_timer.models import Reminder

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def keep_the_test_connection(monkeypatch):
    # close_old_connections() suits a long-running worker, but would close the connection that
    # pytest wraps in a transaction.
    monkeypatch.setattr(
        "interview_timer.management.commands.run_timer_worker.close_old_connections", lambda: None
    )


def test_once_runs_a_single_pass_and_exits(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2, seconds=10))

    call_command("run_timer_worker", "--once")

    visit.refresh_from_db()
    assert visit.extensions_used == 1
    assert Reminder.objects.get(visit=visit).status == "sent"
    assert len(mail.outbox) == 1


def test_a_failing_step_is_logged_and_does_not_stop_the_pass(monkeypatch, caplog):
    def boom():
        raise RuntimeError("database hiccup")

    monkeypatch.setattr(
        "interview_timer.management.commands.run_timer_worker.process_next_due_visit", boom
    )

    call_command("run_timer_worker", "--once")  # must not raise

    assert "Timer worker step failed" in caplog.text
