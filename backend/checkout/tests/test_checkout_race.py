import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection

from accounts.models import Account
from checkout.services import AlreadyCheckedOut, checkout_visit
from visits.models import Visit


@pytest.mark.django_db
def test_second_checkout_is_refused_and_changes_nothing(make_visit, ta):
    visit = make_visit()
    first = checkout_visit(visit.pk, by_account=ta)

    other = Account.objects.create_account("other@example.com", "Other", "ta", "pass1234")
    with pytest.raises(AlreadyCheckedOut):
        checkout_visit(visit.pk, by_account=other)

    visit.refresh_from_db()
    assert visit.checked_out_by_id == ta.pk
    assert visit.checked_out_at == first.checked_out_at


@pytest.mark.django_db(transaction=True)
def test_two_simultaneous_checkouts_record_exactly_one(make_visit, ta):
    visit = make_visit()
    other = Account.objects.create_account("other@example.com", "Other", "ta", "pass1234")
    barrier = threading.Barrier(2)

    def attempt(account):
        barrier.wait()
        try:
            checkout_visit(visit.pk, by_account=account)
            return "ok"
        except AlreadyCheckedOut:
            return "lost"
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = sorted(
            f.result() for f in [pool.submit(attempt, ta), pool.submit(attempt, other)]
        )

    assert results == ["lost", "ok"]
    visit.refresh_from_db()
    assert visit.outcome == "left_before_interview"
    assert Visit.objects.filter(checked_out_at__isnull=False).count() == 1
