from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from ninja import Router

from . import services
from .errors import ApiError
from .models import Account, Role
from .permissions import check_csrf, require_role
from .schemas import (
    DetailOut,
    LoginIn,
    MeOut,
    PasswordResetIn,
    PasswordSetIn,
    TaMemberIn,
    TaMemberOut,
    me_out,
)
from .tokens import link_token_generator

router = Router()
ta_router = Router()


@router.get("/csrf", auth=None, include_in_schema=False)
@ensure_csrf_cookie
@csrf_exempt
def csrf(request):
    return HttpResponse(status=204)


@router.post("/auth/login", auth=None, response=MeOut)
def login_view(request, data: LoginIn):
    check_csrf(request)
    account = authenticate(request, username=data.email, password=data.password)
    if account is None:
        if getattr(request, "login_locked", False):
            raise ApiError(401, "Too many wrong passwords. Try again after 15 minutes.", "locked")
        raise ApiError(401, "Email or password is incorrect.", "invalid_credentials")
    login(request, account)
    request.session["last_activity"] = int(timezone.now().timestamp())
    return me_out(account)


@router.post("/auth/logout", response={204: None})
def logout_view(request):
    logout(request)  # this session only
    return 204, None


@router.get("/auth/me", response=MeOut)
def me(request):
    return me_out(request.user)


def invalid_link():
    return ApiError(400, "This link has expired. Ask for a new one.", "invalid_link")


@router.post("/auth/password-set", auth=None, response=DetailOut)
def password_set(request, data: PasswordSetIn):
    """Set a password from an invite or reset link."""
    check_csrf(request)
    try:
        pk = int(force_str(urlsafe_base64_decode(data.uid)))
    except (ValueError, TypeError, OverflowError):
        raise invalid_link() from None

    with transaction.atomic():
        account = Account.objects.select_for_update().filter(pk=pk).first()
        if (
            account is None
            or not account.is_active
            or not link_token_generator.check_token(account, data.token)
        ):
            raise invalid_link()
        try:
            validate_password(data.new_password, account)
        except ValidationError as e:
            raise ApiError(
                400, "This password is not allowed.", "password_rules", {"new_password": e.messages}
            ) from None
        account.set_password(data.new_password)  # also ends every session of the account
        account.failed_login_count = 0
        account.locked_until = None
        account.link_version = F("link_version") + 1
        account.save(
            update_fields=["password", "failed_login_count", "locked_until", "link_version"]
        )
    return {"detail": "Password set. You can now sign in."}


@router.post("/auth/password-reset", auth=None, response=DetailOut)
def password_reset(request, data: PasswordResetIn):
    """Same answer for every email, so nobody can learn which emails have accounts."""
    check_csrf(request)
    account = Account.objects.filter(email=data.email.lower(), is_active=True).first()
    if account:
        # ponytail: the email is sent inline, so an active account answers a little slower;
        # move sending to a queue if that timing difference ever matters.
        services.send_reset(account)
    return {"detail": "If an active account uses this email, a reset link has been sent to it."}


@router.post("/accounts/{account_id}/send-reset", response={204: None})
def send_reset_link(request, account_id: int):
    require_role(request, Role.ADMIN)
    account = Account.objects.filter(pk=account_id).exclude(role=Role.ADMIN).first()
    if account is None:
        raise ApiError(404, "Account not found.", "not_found")
    if not account.is_active:
        raise ApiError(409, "This account is deactivated.", "inactive")
    services.send_reset(account)
    return 204, None


@router.post("/accounts/{account_id}/resend-invite", response={204: None})
def resend_invite(request, account_id: int):
    require_role(request, Role.ADMIN, Role.TA)
    account = Account.objects.filter(pk=account_id).exclude(role=Role.ADMIN).first()
    if account is None:
        raise ApiError(404, "Account not found.", "not_found")
    if request.user.role == Role.TA and account.role != Role.INTERVIEWER:
        raise ApiError(403, "You do not have permission to do this.", "forbidden")
    if not account.is_active:
        raise ApiError(409, "This account is deactivated.", "inactive")
    if account.has_password:
        raise ApiError(
            409, "This account already has a password. Send a reset link.", "has_password"
        )
    services.send_invite(account)
    return 204, None


def _ta_member(account_id):
    account = Account.objects.filter(pk=account_id, role=Role.TA).first()
    if account is None:
        raise ApiError(404, "TA member not found.", "not_found")
    return account


@ta_router.get("", response=list[TaMemberOut])
def list_ta_members(request):
    require_role(request, Role.ADMIN)
    return Account.objects.filter(role=Role.TA).order_by("name")


@ta_router.post("", response={201: TaMemberOut})
def add_ta_member(request, data: TaMemberIn):
    require_role(request, Role.ADMIN)
    return 201, services.create_account(data.email, data.name, Role.TA)


@ta_router.post("/{account_id}/deactivate", response=TaMemberOut)
def deactivate_ta_member(request, account_id: int):
    require_role(request, Role.ADMIN)
    return services.set_active(_ta_member(account_id), False)


@ta_router.post("/{account_id}/reactivate", response=TaMemberOut)
def reactivate_ta_member(request, account_id: int):
    require_role(request, Role.ADMIN)
    return services.set_active(_ta_member(account_id), True)
