import itertools
from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts.models import Account
from visits.models import Candidate, Visit


@pytest.fixture
def ta():
    return Account.objects.create_account("ta@example.com", "Tess", "ta", "pass1234")


@pytest.fixture
def interviewer():
    return Account.objects.create_account("iv@example.com", "Ivy", "interviewer", "pass1234")


@pytest.fixture
def client_for():
    def make(account):
        client = Client()
        client.force_login(account)
        session = client.session
        session["last_activity"] = 9999999999
        session.save()
        return client

    return make


def move_start(visit, started_ago, extensions=0):
    """Pretend the interview started `started_ago` ago and `extensions` extensions were applied."""
    started = timezone.now() - started_ago
    Visit.objects.filter(pk=visit.pk).update(
        interview_started_at=started,
        limit_at=started + timedelta(hours=2) + timedelta(minutes=15) * extensions,
        extensions_used=extensions,
    )
    visit.refresh_from_db()
    return visit


@pytest.fixture
def make_visit(ta, interviewer):
    numbers = itertools.count(1)

    def make(with_interviewer=True, started_ago=None, extensions=0):
        n = next(numbers)
        visit = Visit.objects.create(
            candidate=Candidate.objects.create(email=f"cand{n}@example.com"),
            candidate_name=f"Cand {n}",
            candidate_phone="555-0100",
            role="Engineer",
            checked_in_by=ta,
            interviewer=interviewer if with_interviewer else None,
        )
        if started_ago is not None:
            move_start(visit, started_ago, extensions)
        return visit

    return make
