from datetime import UTC, datetime, timedelta
from unittest import mock

import pytest

from checkout.services import checkout_visit
from visits.models import Visit

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 12, 14, 15, 0, tzinfo=UTC)


def in_interview(make_visit, started_ago, extensions=0):
    visit = make_visit()
    started = NOW - started_ago
    Visit.objects.filter(pk=visit.pk).update(
        interview_started_at=started,
        limit_at=started + timedelta(hours=2) + timedelta(minutes=15) * extensions,
        extensions_used=extensions,
    )
    return visit


def checkout_at(visit, ta):
    with mock.patch("django.utils.timezone.now", return_value=NOW):
        return checkout_visit(visit.pk, by_account=ta)


@pytest.mark.parametrize(
    ("started_ago", "extensions", "expected"),
    [
        (timedelta(hours=1), 0, "finished_within_limit"),
        (timedelta(hours=2), 0, "finished_within_limit"),  # exactly 2h is still within the limit
        (timedelta(hours=2, seconds=1), 0, "finished_during_extension"),  # worker has not run yet
        (timedelta(hours=2, minutes=10), 1, "finished_during_extension"),
    ],
)
def test_outcome_comes_from_elapsed_time(make_visit, ta, started_ago, extensions, expected):
    visit = in_interview(make_visit, started_ago, extensions)

    result = checkout_at(visit, ta)

    assert result.outcome == expected
    assert result.checked_out_at == NOW
    assert result.checked_out_by_id == ta.pk
    assert result.checked_out_by_system is False
    assert result.total_interview_time == started_ago


def test_exactly_one_actor_is_required(make_visit, ta):
    visit = in_interview(make_visit, timedelta(hours=1))
    with pytest.raises(ValueError):
        checkout_visit(visit.pk)
    with pytest.raises(ValueError):
        checkout_visit(visit.pk, by_account=ta, by_system=True)
    visit.refresh_from_db()
    assert visit.checked_out_at is None


def test_unknown_visit_raises_does_not_exist(ta):
    with pytest.raises(Visit.DoesNotExist):
        checkout_visit(999999, by_account=ta)
