from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import Account
from visits.models import Candidate, Visit

pytestmark = pytest.mark.django_db

HOUR = timedelta(hours=1)


@pytest.fixture
def ta():
    return Account.objects.create_account("ta@example.com", "Tess", "ta", "pass1234")


@pytest.fixture
def visit(ta):
    return Visit.objects.create(
        candidate=Candidate.objects.create(email="ann@example.com"),
        candidate_name="Ann",
        candidate_phone="555",
        role="Engineer",
        checked_in_by=ta,
    )


def closed(ta, **overrides):
    """A valid closed row, with some fields overridden to break exactly one rule."""
    fields = {
        "checked_out_at": timezone.now(),
        "checked_out_by": ta,
        "checked_out_by_system": False,
        "outcome": "finished_within_limit",
        "total_interview_time": HOUR,
    }
    fields.update(overrides)
    return fields


def refused(visit, constraint, **fields):
    with pytest.raises(IntegrityError) as error, transaction.atomic():
        Visit.objects.filter(pk=visit.pk).update(**fields)
    assert constraint in str(error.value)


def test_a_valid_closed_row_is_accepted(visit, ta):
    Visit.objects.filter(pk=visit.pk).update(**closed(ta))
    Visit.objects.filter(pk=visit.pk).update(
        **closed(ta, outcome="left_before_interview", total_interview_time=None)
    )
    Visit.objects.filter(pk=visit.pk).update(
        **closed(ta, checked_out_by=None, checked_out_by_system=True)
    )


def test_outcome_must_be_one_of_the_four_values(visit, ta):
    refused(visit, "visit_outcome_valid", **closed(ta, outcome="bogus"))


def test_outcome_is_set_exactly_when_the_visit_is_checked_out(visit, ta):
    refused(
        visit,
        "visit_outcome_iff_checked_out",
        outcome="finished_within_limit",
        total_interview_time=HOUR,
    )
    refused(
        visit,
        "visit_outcome_iff_checked_out",
        **closed(ta, outcome=None, total_interview_time=None),
    )


def test_exactly_one_actor_checks_out(visit, ta):
    refused(visit, "visit_checked_out_by_one_actor", **closed(ta, checked_out_by=None))
    refused(visit, "visit_checked_out_by_one_actor", **closed(ta, checked_out_by_system=True))
    refused(visit, "visit_checked_out_by_one_actor", checked_out_by=ta)  # actor on an open visit


def test_total_time_is_set_unless_they_left_before_the_interview(visit, ta):
    refused(visit, "visit_total_time_matches_outcome", **closed(ta, total_interview_time=None))
    refused(
        visit,
        "visit_total_time_matches_outcome",
        **closed(ta, outcome="left_before_interview"),  # total time still set
    )
