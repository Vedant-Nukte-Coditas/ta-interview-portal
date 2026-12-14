import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone

from checkout.services import AlreadyCheckedOut, checkout_visit
from visits.models import Visit


def started(visit, started_ago, extensions):
    start = timezone.now() - started_ago
    Visit.objects.filter(pk=visit.pk).update(
        interview_started_at=start,
        limit_at=start + timedelta(hours=2) + timedelta(minutes=15) * extensions,
        extensions_used=extensions,
    )
    visit.refresh_from_db()
    return visit


@pytest.mark.django_db
def test_system_checkout_uses_the_limit_time_even_when_called_late(make_visit):
    visit = started(make_visit(), timedelta(hours=3), extensions=2)  # limit passed 30 minutes ago
    limit = visit.limit_at

    result = checkout_visit(visit.pk, by_system=True)

    assert result.checked_out_by_system is True
    assert result.checked_out_by_id is None
    assert result.outcome == "auto_checkout_after_second_extension"
    assert result.checked_out_at == limit  # not "now"
    assert result.total_interview_time == timedelta(hours=2, minutes=30)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("started_ago", "extensions"),
    [
        (None, 0),  # waiting: never started
        (timedelta(hours=3), 1),  # fewer than two extensions
        (timedelta(hours=1), 2),  # limit still in the future
    ],
)
def test_system_checkout_refuses_visits_that_are_not_eligible(make_visit, started_ago, extensions):
    visit = make_visit()
    if started_ago is not None:
        started(visit, started_ago, extensions)

    with pytest.raises(ValueError):
        checkout_visit(visit.pk, by_system=True)

    visit.refresh_from_db()
    assert visit.checked_out_at is None


@pytest.mark.django_db
def test_a_person_who_checked_out_first_wins_over_the_system(make_visit, ta):
    visit = started(make_visit(), timedelta(hours=3), extensions=2)
    checkout_visit(visit.pk, by_account=ta)

    with pytest.raises(AlreadyCheckedOut):
        checkout_visit(visit.pk, by_system=True)

    visit.refresh_from_db()
    assert visit.checked_out_by_id == ta.pk
    assert visit.checked_out_by_system is False


@pytest.mark.django_db(transaction=True)
def test_concurrent_person_and_system_checkout_record_exactly_one(make_visit, ta):
    visit = started(make_visit(), timedelta(hours=3), extensions=2)
    barrier = threading.Barrier(2)

    def attempt(**who):
        barrier.wait()
        try:
            checkout_visit(visit.pk, **who)
            return "ok"
        except AlreadyCheckedOut:
            return "lost"
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(attempt, by_account=ta), pool.submit(attempt, by_system=True)]
        results = sorted(f.result() for f in futures)

    assert results == ["lost", "ok"]
    visit.refresh_from_db()
    assert visit.checked_out_by_system != (visit.checked_out_by_id is not None)
