from datetime import timedelta

import pytest

from checkout.services import checkout_visit
from visits.models import Visit


@pytest.fixture
def finished(make_visit, ta):
    """A closed visit. started=True: interviewed then finished; False: left before the interview."""

    def make(started=True, with_interviewer=True, checked_in_ago=None):
        visit = make_visit(
            with_interviewer=with_interviewer, started_ago=timedelta(hours=1) if started else None
        )
        checkout_visit(visit.pk, by_account=ta)
        if checked_in_ago is not None:
            from django.utils import timezone

            Visit.objects.filter(pk=visit.pk).update(checked_in_at=timezone.now() - checked_in_ago)
        return Visit.objects.get(pk=visit.pk)

    return make
