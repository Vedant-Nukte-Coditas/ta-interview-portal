from django.middleware.csrf import CsrfViewMiddleware

from .errors import ApiError


def require_role(request, *roles):
    """Raise 403 unless the signed-in account has one of the given roles."""
    if request.user.role not in roles:
        raise ApiError(403, "You do not have permission to do this.", "forbidden")


def check_csrf(request):
    """CSRF check for public POST endpoints (Ninja checks only cookie-authenticated ones)."""
    if CsrfViewMiddleware(lambda r: None).process_view(request, None, (), {}) is not None:
        raise ApiError(403, "CSRF check failed. Reload the page and try again.", "csrf_failed")
