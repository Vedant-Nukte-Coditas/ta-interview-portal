import pytest

from checkout.services import AlreadyCheckedOut, checkout_visit
from visits.models import Visit

pytestmark = pytest.mark.django_db


def test_checking_out_a_waiting_visit_records_that_they_left(make_visit, ta):
    visit = make_visit()

    result = checkout_visit(visit.pk, by_account=ta)

    assert result.outcome == "left_before_interview"
    assert result.interview_started_at is None
    assert result.total_interview_time is None
    assert result.checked_out_by_id == ta.pk
    assert result.checked_out_at is not None


def test_a_second_checkout_is_refused(make_visit, ta):
    visit = make_visit()
    checkout_visit(visit.pk, by_account=ta)
    with pytest.raises(AlreadyCheckedOut):
        checkout_visit(visit.pk, by_account=ta)


def test_the_candidate_can_check_in_again_afterwards(make_visit, ta):
    visit = make_visit()
    checkout_visit(visit.pk, by_account=ta)

    again = Visit.objects.create(
        candidate=visit.candidate,
        candidate_name="Cand",
        candidate_phone="555",
        role="Engineer",
        checked_in_by=ta,
    )

    assert again.candidate_id == visit.candidate_id
