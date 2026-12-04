"""Read-only public demo, matching the Striva DEMO_MODE contract."""

from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _

READ_ONLY_CODE = "DEMO_MODE_READ_ONLY"
READ_ONLY_DETAIL = "This is a demo. For safety, every change is disabled."

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
# Session endpoints a visitor needs in order to look around. Language and
# theme are the only preference writes a demo visitor can keep.
_WRITE_ALLOWLIST_SUFFIXES = (
    "/login",
    "/logout",
    "/auth/refresh",
    "/token/refresh",
    "/settings/theme",
    "/settings/language",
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
            return _refuse(request)
        return self.get_response(request)


def _refuse(request):
    """Tell the visitor the demo is read-only, in the active interface language."""
    detail = _(READ_ONLY_DETAIL)
    payload = {"code": READ_ONLY_CODE, "detail": detail, "error": detail}
    if request.headers.get("HX-Request") or not _is_browser_navigation(request):
        return JsonResponse(payload, status=403)
    messages.error(request, detail)
    return redirect(_safe_return_url(request))


def _is_browser_navigation(request):
    """A normal form submit asks for HTML. HTMX and API clients do not."""
    accept = request.headers.get("Accept", "")
    return "text/html" in accept


def _safe_return_url(request):
    candidate = request.META.get("HTTP_REFERER") or "/"
    if url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return "/"
