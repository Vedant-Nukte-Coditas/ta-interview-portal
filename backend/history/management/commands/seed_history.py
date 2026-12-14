import os
import random
from collections import Counter
from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import Account, Role
from interview_timer.models import Reminder
from visits.models import Candidate, Visit
from visits.rules import EXTENSION, INTERVIEW_LIMIT

ROLES = ["Backend Engineer", "Frontend Engineer", "QA Engineer", "Designer", "Data Analyst"]
FIRST = ["Alex", "Sam", "Priya", "Chen", "Maria", "Omar", "Lena", "Ravi", "Zoe", "Ken"]
LAST = ["Smith", "Patel", "Garcia", "Nguyen", "Brown", "Khan", "Rossi", "Kim", "Ivanov", "Lee"]
# Weights: most visits finish normally, few run into extensions or leave early.
OUTCOMES = [
    (Visit.Outcome.FINISHED_WITHIN_LIMIT, 60),
    (Visit.Outcome.FINISHED_DURING_EXTENSION, 20),
    (Visit.Outcome.AUTO_CHECKOUT, 5),
    (Visit.Outcome.LEFT_BEFORE_INTERVIEW, 15),
]


def _accounts(password):
    """Test accounts, created if missing. int5 is deactivated."""
    wanted = [("ta1@example.test", "Test TA", Role.TA)] + [
        (f"int{i}@example.test", f"Test Interviewer {i}", Role.INTERVIEWER) for i in range(1, 6)
    ]
    out = []
    for email, name, role in wanted:
        account = Account.objects.filter(email=email).first()
        if account is None:
            account = Account.objects.create_account(email, name, role, password)
        out.append(account)
    Account.objects.filter(email="int5@example.test").update(is_active=False)
    return out[0], out[1:]


def _build(rng, outcome, checked_in_at, candidate, ta, interviewers):
    """One closed visit that satisfies every Visit constraint (same rules as checkout_visit)."""
    visit = Visit(
        candidate=candidate,
        candidate_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
        candidate_phone=f"+1555{rng.randrange(1_000_000, 9_999_999)}",
        role=rng.choice(ROLES),
        checked_in_at=checked_in_at,
        checked_in_by=ta,
        outcome=outcome,
        checked_out_by=ta,
        checked_out_by_system=False,
    )
    interviewer = rng.choice(interviewers)
    if outcome == Visit.Outcome.LEFT_BEFORE_INTERVIEW:
        visit.interviewer = interviewer if rng.random() < 0.5 else None
        visit.checked_out_at = checked_in_at + timedelta(minutes=rng.randrange(5, 90))
        return visit, 0

    started = checked_in_at + timedelta(minutes=rng.randrange(5, 60))
    visit.interviewer = interviewer
    visit.interview_started_at = started
    if outcome == Visit.Outcome.FINISHED_WITHIN_LIMIT:
        extensions, total = 0, timedelta(minutes=rng.randrange(20, 120))
    elif outcome == Visit.Outcome.FINISHED_DURING_EXTENSION:
        extensions = rng.choice([1, 2])
        total = INTERVIEW_LIMIT + EXTENSION * (extensions - 1) + timedelta(
            minutes=rng.randrange(1, 15)
        )
    else:
        extensions = 2
        total = INTERVIEW_LIMIT + 2 * EXTENSION
        visit.checked_out_by, visit.checked_out_by_system = None, True
    visit.extensions_used = extensions
    visit.limit_at = started + INTERVIEW_LIMIT + extensions * EXTENSION
    visit.checked_out_at = started + total
    visit.total_interview_time = total
    return visit, extensions


class Command(BaseCommand):
    help = "Create synthetic multi-year visit history for the 3-second check (module 005)."

    def add_arguments(self, parser):
        parser.add_argument("--years", type=int, default=5)
        parser.add_argument("--visits-per-month", type=int, default=400)

    def handle(self, *args, years, visits_per_month, **options):
        password = os.environ.get("SEED_PASSWORD")
        if not password:
            raise CommandError("Set the SEED_PASSWORD environment variable.")
        try:
            validate_password(password)
        except ValidationError as e:
            raise CommandError("SEED_PASSWORD: " + " ".join(e.messages)) from None

        rng = random.Random(42)  # same data every run
        total = years * 12 * visits_per_month
        now = timezone.now()
        span = years * 365 * 24 * 3600
        outcomes = [o for o, w in OUTCOMES for _ in range(w)]

        with transaction.atomic():
            ta, interviewers = _accounts(password)
            pool = max(1, int(total * 0.8))  # fewer people than visits, so some return
            Candidate.objects.bulk_create(
                [Candidate(email=f"seed{n}@example.test") for n in range(pool)],
                ignore_conflicts=True,
            )
            candidates = list(Candidate.objects.filter(email__startswith="seed").order_by("id"))

            built = []
            for _ in range(total):
                # Leave a day before "now": a seeded interview never overlaps today's real ones.
                at = now - timedelta(days=1, seconds=rng.randrange(span))
                built.append(
                    _build(rng, rng.choice(outcomes), at, rng.choice(candidates), ta, interviewers)
                )
            Visit.objects.bulk_create([v for v, _ in built], batch_size=2000)

            Reminder.objects.bulk_create(
                [
                    Reminder(
                        visit=v,
                        number=n,
                        attempted_at=v.interview_started_at + INTERVIEW_LIMIT + (n - 1) * EXTENSION,
                        status=Reminder.Status.SENT
                        if rng.random() < 0.9
                        else Reminder.Status.FAILED,
                    )
                    for v, ext in built
                    for n in range(1, ext + 1)
                ],
                batch_size=2000,
            )

        returning = Counter(v.candidate.email for v, _ in built).most_common(1)[0][0]
        self.stdout.write(self.style.SUCCESS(f"Created {len(built)} visits."))
        self.stdout.write(f"Returning candidate: {returning}")
