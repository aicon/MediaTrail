"""Read-only public demo, matching the Striva DEMO_MODE contract."""

from functools import wraps

from django.conf import settings
from django.http import JsonResponse

READ_ONLY_CODE = "DEMO_MODE_READ_ONLY"
READ_ONLY_DETAIL = "Demo mode is read-only. Changes are disabled."

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
# Session endpoints a visitor needs in order to look around. Everything else
# that writes — including signup, imports, and provider sync — stays closed.
_WRITE_ALLOWLIST_SUFFIXES = (
    "/login",
    "/logout",
    "/auth/refresh",
    "/token/refresh",
)


def demo_seed_enabled():
    """Whether startup should load the demo account and sample library."""
    return bool(settings.DEMO_MODE or settings.DEMO_SEED_DATA)


def external_sync_enabled():
    """Provider and companion sync stay off while the instance is a read-only demo."""
    return not settings.DEMO_MODE


def skip_external_sync_in_demo(func):
    """Return immediately from a provider/import task when demo mode is on."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not external_sync_enabled():
            return None
        return func(*args, **kwargs)

    return wrapper


def _is_allowed(method, path):
    """Whether this request may proceed while demo mode is on."""
    if method in _SAFE_METHODS:
        return True
    normalized = path.rstrip("/") or "/"
    return method == "POST" and normalized.endswith(_WRITE_ALLOWLIST_SUFFIXES)


class DemoReadOnlyMiddleware:
    """Block data-changing requests when ``DEMO_MODE`` is enabled."""

    def __init__(self, get_response):
        """Store the next middleware."""
        self.get_response = get_response

    def __call__(self, request):
        """Pass reads and the session allow-list through; refuse every other write."""
        if settings.DEMO_MODE and not _is_allowed(request.method.upper(), request.path):
            return JsonResponse(
                {"code": READ_ONLY_CODE, "detail": READ_ONLY_DETAIL},
                status=403,
            )
        return self.get_response(request)
