from django.db import IntegrityError, transaction

from accounts import services as account_services
from accounts.errors import ApiError
from accounts.models import Account, Role

from .models import Candidate, Visit


def active_interviewer(interviewer_id):
    """The active interviewer account, or a 400 on the interviewer_id field."""
    account = Account.objects.filter(
        pk=interviewer_id, role=Role.INTERVIEWER, is_active=True
    ).first()
    if account is None:
        raise ApiError(
            400,
            "Some fields are not valid.",
            "validation",
            {"interviewer_id": ["Choose an active interviewer."]},
        )
    return account


def _is_open_visit_conflict(error):
    diag = getattr(error.__cause__, "diag", None)
    return getattr(diag, "constraint_name", None) == "visit_one_open_per_candidate"


def check_in(by_account, email, name, phone, role, interviewer_id=None):
    """Create a waiting visit. The database constraint is what stops two open visits."""
    interviewer = active_interviewer(interviewer_id) if interviewer_id is not None else None
    with transaction.atomic():
        candidate, _ = Candidate.objects.get_or_create(email=email.strip().lower())
        try:
            with transaction.atomic():  # savepoint, so a conflict does not poison the outer one
                visit = Visit.objects.create(
                    candidate=candidate,
                    candidate_name=name,
                    candidate_phone=phone,
                    role=role,
                    checked_in_by=by_account,
                    interviewer=interviewer,
                )
        except IntegrityError as error:
            if _is_open_visit_conflict(error):
                raise ApiError(
                    409, "This candidate is already on site.", "already_on_site"
                ) from None
            raise
    visit.candidate = candidate
    return visit


def _interviewer(account_id):
    account = Account.objects.filter(pk=account_id, role=Role.INTERVIEWER).first()
    if account is None:
        raise ApiError(404, "Interviewer not found.", "not_found")
    return account


def add_interviewer(name, email):
    """An interviewer is an Account with role = interviewer; 006 sends the invite."""
    return account_services.create_account(email, name, Role.INTERVIEWER)


def update_interviewer(account_id, name=None, email=None):
    account = _interviewer(account_id)
    email_changed = email is not None and email != account.email
    if name is not None:
        account.name = name
    if email is not None:
        account.email = email
    try:
        with transaction.atomic():
            account.save(update_fields=["name", "email"])
    except IntegrityError:
        raise ApiError(409, "This email already belongs to an account.", "email_taken") from None
    if email_changed and not account.has_password:
        account_services.send_invite(account)  # to the new address; old links die with the email
    return account


def set_interviewer_active(account_id, active):
    return account_services.set_active(_interviewer(account_id), active)


def assign_interviewer(visit_id, interviewer_id):
    """Record or replace the interviewer while the visit is still waiting.

    One guarded UPDATE decides: a page left open from before the start still loses the race.
    """
    interviewer = active_interviewer(interviewer_id)
    changed = Visit.objects.filter(
        id=visit_id, interview_started_at__isnull=True, checked_out_at__isnull=True
    ).update(interviewer=interviewer)
    if not changed:
        if not Visit.objects.filter(id=visit_id).exists():
            raise ApiError(404, "Visit not found.", "not_found")
        raise ApiError(
            409,
            "The interviewer cannot be changed after the interview has started.",
            "interviewer_locked",
        )
    return Visit.objects.select_related("candidate", "checked_in_by", "interviewer").get(
        pk=visit_id
    )
