from django.conf import settings
from django.http import FileResponse, Http404
from django.urls import path, re_path

from .api import api


def spa(request):
    """Serve the built React app for every path outside /api."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        raise Http404("Frontend is not built. Run `npm run build` in frontend/.")
    return FileResponse(open(index, "rb"), content_type="text/html")


urlpatterns = [
    path("api/", api.urls),
    re_path(r"^(?!api/).*$", spa),
]
