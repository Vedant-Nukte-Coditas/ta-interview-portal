from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail

from checkout.services import AlreadyCheckedOut, checkout_visit
from interview_timer import services
from interview_timer.models import Reminder

pytestmark = pytest.mark.django_db

SECONDS_LATE = timedelta(seconds=10)


def run_pass():
    steps = 0
    while services.process_next_due_visit():
        steps += 1
    return steps


def test_visit_at_the_end_of_its_second_extension_is_checked_out_by_the_system(make_visit):
    visit = make_visit(started_ago=timedelta(hours=2, minutes=30) + SECONDS_LATE, extensions=2)
    limit = visit.limit_at

    assert services.process_next_due_visit() is True

    visit.refresh_from_db()
    assert visit.checked_out_by_system is True
    assert visit.checked_out_by_id is None
    assert visit.outcome == "auto_checkout_after_second_extension"
    assert visit.checked_out_at == limit
    assert visit.total_interview_time == timedelta(hours=2, minutes=30)
    assert not Reminder.objects.exists()  # no third reminder
    assert mail.outbox == []
    assert services.process_next_due_visit() is False


def test_catch_up_after_an_outage_runs_both_extensions_and_the_checkout(make_visit):
    visit = make_visit(started_ago=timedelta(hours=3))  # limit passed an hour ago

    assert run_pass() == 3  # extension 1, extension 2, automatic checkout

    visit.refresh_from_db()
    assert visit.extensions_used == 2
    assert visit.checked_out_at == visit.interview_started_at + timedelta(hours=2, minutes=30)
    assert visit.outcome == "auto_checkout_after_second_extension"
    assert list(Reminder.objects.order_by("number").values_list("number", "status")) == [
        (1, "failed"),
        (2, "failed"),
    ]
    assert mail.outbox == []


def test_a_persons_checkout_recorded_first_wins_and_the_worker_does_nothing(make_visit, ta):
    visit = make_visit(started_ago=timedelta(hours=2, minutes=30) + SECONDS_LATE, extensions=2)
    checkout_visit(visit.pk, by_account=ta)

    assert run_pass() == 0

    visit.refresh_from_db()
    assert visit.checked_out_by_id == ta.pk
    assert visit.checked_out_by_system is False
    assert mail.outbox == []


def test_losing_the_race_inside_the_step_is_not_an_error(make_visit):
    make_visit(started_ago=timedelta(hours=2, minutes=30) + SECONDS_LATE, extensions=2)

    with mock.patch("interview_timer.services.checkout_visit", side_effect=AlreadyCheckedOut):
        assert services.process_next_due_visit() is True  # handled; nothing raised
