from django.contrib.auth import logout
from django.utils import timezone

IDLE_SECONDS = 2 * 60 * 60


class SessionActivityMiddleware:
    """End a signed-in session after 2 hours idle or at office midnight.

    Requests with `X-Background-Poll: 1` are checked but do not count as activity.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            now = timezone.now()
            last = request.session.get("last_activity")
            midnight = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)
            if last is None or now.timestamp() - last > IDLE_SECONDS or last < midnight.timestamp():
                logout(request)
            elif request.headers.get("X-Background-Poll") != "1":
                request.session["last_activity"] = int(now.timestamp())
        return self.get_response(request)
