from ninja import NinjaAPI
from ninja.errors import AuthenticationError, ValidationError
from ninja.security import django_auth

from accounts.api import router as accounts_router
from accounts.api import ta_router
from accounts.errors import ApiError
from checkout.api import router as checkout_router
from history.api import router as history_router
from interview_timer.api import router as timer_router
from live_view.api import router as live_view_router
from visits.api import router as visits_router

api = NinjaAPI(auth=django_auth, urls_namespace="api")


@api.exception_handler(ApiError)
def on_api_error(request, exc):
    body = {"detail": exc.message, "code": exc.code}
    if exc.errors:
        body["errors"] = exc.errors
    return api.create_response(request, body, status=exc.status_code)


@api.exception_handler(AuthenticationError)
def on_not_authenticated(request, exc):
    body = {"detail": "Sign in to continue.", "code": "not_authenticated"}
    return api.create_response(request, body, status=401)


@api.exception_handler(ValidationError)
def on_validation_error(request, exc):
    # 400, not Ninja's default 422, for every module.
    errors = {}
    for err in exc.errors:
        errors.setdefault(str(err["loc"][-1]), []).append(err["msg"])
    body = {"detail": "Some fields are not valid.", "code": "validation", "errors": errors}
    return api.create_response(request, body, status=400)


api.add_router("", accounts_router)
api.add_router("/ta-members", ta_router)
api.add_router("", visits_router)
api.add_router("", timer_router)
api.add_router("", checkout_router)
api.add_router("", live_view_router)
api.add_router("", history_router)
