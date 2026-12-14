from datetime import timedelta
from smtplib import SMTPException
from unittest import mock

import pytest
from django.conf import settings
from django.core import mail

from checkout.services import checkout_visit
from interview_timer import services
from interview_timer.models import Reminder
from visits.models import Visit

pytestmark = pytest.mark.django_db

SECONDS_LATE = timedelta(seconds=10)  # crossed its limit 10 seconds ago: well within a minute


def run_pass():
    steps = 0
    while services.process_next_due_visit():
        steps += 1
    return steps


def test_first_extension_adds_fifteen_minutes_and_sends_the_reminder(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2) + SECONDS_LATE)
    old_limit = visit.limit_at

    assert services.process_next_due_visit() is True

    visit.refresh_from_db()
    assert visit.extensions_used == 1
    assert visit.limit_at == old_limit + timedelta(minutes=15)  # from the old limit, not from now
    assert visit.limit_at == visit.interview_started_at + timedelta(hours=2, minutes=15)
    reminder = Reminder.objects.get(visit=visit)
    assert (reminder.number, reminder.status) == (1, "sent")

    [message] = mail.outbox
    assert message.subject == "Your interview time has been extended"
    assert message.from_email == settings.DEFAULT_FROM_EMAIL
    assert message.to == ["cand1@example.com"]
    assert message.body.startswith("Hi Cand 1, your interview for Engineer has gone past")
    assert "We have extended it by 15 minutes. Extension 1 of 2." in message.body
    assert services.process_next_due_visit() is False  # not due any more


def test_second_extension(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2, minutes=15) + SECONDS_LATE, extensions=1)

    assert services.process_next_due_visit() is True

    visit.refresh_from_db()
    assert visit.extensions_used == 2
    assert visit.limit_at == visit.interview_started_at + timedelta(hours=2, minutes=30)
    assert Reminder.objects.get(visit=visit).number == 2
    assert "Extension 2 of 2." in mail.outbox[0].body


def test_visit_not_yet_due_is_left_alone(make_visit):
    make_visit(started_ago=timedelta(hours=1))
    assert services.process_next_due_visit() is False
    assert not Reminder.objects.exists()


def test_visit_checked_out_before_the_limit_gets_nothing(make_visit, ta):
    visit = make_visit(started_ago=timedelta(hours=2) + SECONDS_LATE)
    checkout_visit(visit.pk, by_account=ta)

    assert services.process_next_due_visit() is False

    visit.refresh_from_db()
    assert visit.extensions_used == 0
    assert not Reminder.objects.exists()
    assert mail.outbox == []


def test_visit_checked_out_between_selection_and_update_gets_nothing(make_visit, ta):
    visit = make_visit(started_ago=timedelta(hours=2) + SECONDS_LATE)
    stale = Visit.objects.get(pk=visit.pk)  # what the worker selected
    checkout_visit(visit.pk, by_account=ta)  # a person won

    assert services._apply_extension(stale) is None

    visit.refresh_from_db()
    assert visit.extensions_used == 0
    assert not Reminder.objects.exists()


def test_email_failure_keeps_the_extension_and_marks_the_reminder_failed(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2) + SECONDS_LATE)

    with mock.patch("interview_timer.emails.send_mail", side_effect=SMTPException("boom")):
        assert services.process_next_due_visit() is True

    visit.refresh_from_db()
    assert visit.extensions_used == 1
    assert Reminder.objects.get(visit=visit).status == "failed"
    assert mail.outbox == []


def test_step_more_than_a_minute_late_extends_but_sends_nothing(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2, minutes=5))  # limit crossed 5 minutes ago

    assert services.process_next_due_visit() is True

    visit.refresh_from_db()
    assert visit.extensions_used == 1
    assert Reminder.objects.get(visit=visit).status == "failed"
    assert mail.outbox == []


def test_catch_up_after_an_outage_runs_every_missed_extension_without_emails(make_visit):
    visit = make_visit(started_ago=timedelta(hours=3))

    assert run_pass() == 3  # extension 1, extension 2, then the automatic checkout

    visit.refresh_from_db()
    assert visit.extensions_used == 2
    assert visit.limit_at == visit.interview_started_at + timedelta(hours=2, minutes=30)
    assert list(Reminder.objects.order_by("number").values_list("number", "status")) == [
        (1, "failed"),
        (2, "failed"),
    ]
    assert mail.outbox == []


def test_a_visit_is_never_extended_a_third_time(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2, minutes=30) + SECONDS_LATE, extensions=2)

    assert services.process_next_due_visit() is True  # the step is the automatic checkout

    visit.refresh_from_db()
    assert visit.extensions_used == 2  # never a third extension
    assert not Reminder.objects.exists()
