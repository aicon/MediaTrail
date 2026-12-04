import logging

import apprise
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.core.cache import cache
from django.db import IntegrityError
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django_celery_beat.models import PeriodicTask

from app.models import Item, MediaTypes
from integrations.imports import nuvio
from app.providers import tmdb
from users.forms import NotificationSettingsForm, PasswordChangeForm, UserUpdateForm
from app.detail_links import DETAIL_LINK_OPTIONS, detail_link_preference_rows
from app.recommendation_sources import (
    RECOMMENDATION_SOURCE_OPTIONS,
    recommendation_source_rows,
    user_has_gemini_key,
)
from users.languages import (
    INTERFACE_LANGUAGE_CHOICES,
    LANGUAGE_AUTO,
    LANGUAGE_CODES,
    resolve_interface_language,
)
from users.models import (
    WATCH_PROVIDER_REGION_UNSET,
    DateFormatChoices,
    QuickWatchDateChoices,
    ThemeChoices,
    TimeFormatChoices,
    WeekStartDayChoices,
)

logger = logging.getLogger(__name__)


@require_http_methods(["GET", "POST"])
def account(request):
    """Update the user's account and import/export data."""
    user_form = UserUpdateForm(instance=request.user)
    password_form = PasswordChangeForm(user=request.user)

    if request.method == "POST":
        # Handle username update
        if "username" in request.POST:
            user_form = UserUpdateForm(request.POST, instance=request.user)

            if user_form.is_valid():
                user_form.save()
                messages.success(request, _("Your profile has been updated!"))
                logger.info(
                    "Successful profile change for user: %s",
                    request.user.username,
                )
                return redirect("account")
            logger.warning(
                "Failed profile change for user: %s - %s",
                request.user.username,
                list(user_form.errors.keys()),
            )

        # Handle password update
        elif any(
            key in request.POST
            for key in ["old_password", "new_password1", "new_password2"]
        ):
            password_form = PasswordChangeForm(user=request.user, data=request.POST)

            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(
                    request,
                    user,
                )
                messages.success(request, _("Your password has been updated!"))
                logger.info(
                    "Successful password change for user: %s",
                    request.user.username,
                )
                return redirect("account")
            logger.warning(
                "Failed password change for user: %s - %s",
                request.user.username,
                list(password_form.errors.keys()),
            )

    context = {
        "user_form": user_form,
        "password_form": password_form,
    }

    return render(request, "users/account.html", context)


@require_http_methods(["GET", "POST"])
def notifications(request):
    """Render the notifications settings page."""
    if request.method == "POST":
        form = NotificationSettingsForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, _("Notification settings updated successfully!"))
        else:
            for errors in form.errors.values():
                for error in errors:
                    messages.error(request, f"{error}")

        return redirect("notifications")

    form = NotificationSettingsForm(instance=request.user)

    return render(
        request,
        "users/notifications.html",
        {
            "form": form,
        },
    )


@require_GET
def search_items(request):
    """Search for items to exclude from notifications."""
    query = request.GET.get("q", "").strip()

    if not query or len(query) <= 1:
        return render(
            request,
            "users/components/search_results.html",
        )

    # Search for items that match the query
    items = (
        Item.objects.filter(
            Q(title__icontains=query),
        )
        .exclude(
            id__in=request.user.notification_excluded_items.values_list(
                "id",
                flat=True,
            ),
        )
        .distinct()[:10]
    )

    return render(
        request,
        "users/components/search_results.html",
        {"items": items, "query": query},
    )


@require_POST
def exclude_item(request):
    """Exclude an item from notifications."""
    item_id = request.POST["item_id"]
    item = get_object_or_404(Item, id=item_id)
    request.user.notification_excluded_items.add(item)

    # Return the updated excluded items list
    excluded_items = request.user.notification_excluded_items.all()

    return render(
        request,
        "users/components/excluded_items.html",
        {"excluded_items": excluded_items},
    )


@require_POST
def include_item(request):
    """Remove an item from the exclusion list."""
    item_id = request.POST["item_id"]
    item = get_object_or_404(Item, id=item_id)
    request.user.notification_excluded_items.remove(item)

    # Return the updated excluded items list
    excluded_items = request.user.notification_excluded_items.all()

    return render(
        request,
        "users/components/excluded_items.html",
        {"excluded_items": excluded_items},
    )


@require_GET
def test_notification(request):
    """Send a test notification to the user."""
    try:
        # Create Apprise instance
        apobj = apprise.Apprise()

        # Add all notification URLs
        notification_urls = [
            url.strip()
            for url in request.user.notification_urls.splitlines()
            if url.strip()
        ]
        if not notification_urls:
            messages.error(request, _("No notification URLs configured."))
            return redirect("notifications")

        for url in notification_urls:
            apobj.add(url)

        # Send test notification
        result = apobj.notify(
            title=_("MediaTrail Test Notification"),
            body=_(
                "This is a test notification from MediaTrail. If you're seeing this, your notifications are working correctly!",
            ),
        )

        if result:
            messages.success(request, _("Test notification sent successfully!"))
        else:
            messages.error(request, _("Failed to send test notification."))
    except Exception:
        logger.exception("Error sending notification")

    return redirect("notifications")


@require_http_methods(["GET", "POST"])
def preferences(request):
    """Render the preferences settings page."""
    media_types = MediaTypes.values
    media_types.remove(MediaTypes.EPISODE.value)
    watch_provider_regions = tmdb.watch_provider_regions()

    if request.method == "GET":
        return render(
            request,
            "users/preferences.html",
            {
                "media_types": media_types,
                "quick_watch_date_choices": QuickWatchDateChoices.choices,
                "date_format_choices": DateFormatChoices.choices,
                "time_format_choices": TimeFormatChoices.choices,
                "week_start_day_choices": WeekStartDayChoices.choices,
                "watch_provider_choices": watch_provider_regions,
                "language_choices": INTERFACE_LANGUAGE_CHOICES,
                "theme_choices": ThemeChoices.choices,
                "detail_link_options": detail_link_preference_rows(request.user),
                "recommendation_source_options": recommendation_source_rows(
                    request.user
                ),
                "has_gemini_key": user_has_gemini_key(request.user),
            },
        )

    # Prevent demo users from updating preferences
    if request.user.is_demo:
        messages.error(request, _("This section is view-only for demo accounts."))
        return redirect("preferences")

    # Process form submission
    language = request.POST.get("language", "")
    if language == LANGUAGE_AUTO or language in LANGUAGE_CODES:
        request.user.language = language
        translation.activate(resolve_interface_language(request, language))

    theme = request.POST.get("theme", "")
    if theme in ThemeChoices.values:
        request.user.theme = theme

    request.user.clickable_media_cards = "clickable_media_cards" in request.POST
    request.user.obfuscate_unseen_episodes = "obfuscate_unseen_episodes" in request.POST
    request.user.quick_watch_date = request.POST.get(
        "quick_watch_date",
        QuickWatchDateChoices.CURRENT_DATE,
    )
    request.user.progress_bar = "progress_bar" in request.POST
    request.user.hide_completed_recommendations = (
        "hide_completed_recommendations" in request.POST
    )
    request.user.hide_zero_rating = "hide_zero_rating" in request.POST
    request.user.date_format = request.POST.get(
        "date_format",
        DateFormatChoices.ISO,
    )
    request.user.time_format = request.POST.get(
        "time_format",
        TimeFormatChoices.HOUR_24,
    )
    week_start_day = request.POST.get("week_start_day")
    if week_start_day in WeekStartDayChoices.values:
        request.user.week_start_day = week_start_day
    media_types_checked = request.POST.getlist("media_types_checkboxes")

    provider_region = request.POST.get("watch_provider_region", "")
    if provider_region in [region[0] for region in watch_provider_regions]:
        request.user.watch_provider_region = provider_region
    else:
        request.user.watch_provider_region = WATCH_PROVIDER_REGION_UNSET

    # Update user preferences for each media type
    for media_type in media_types:
        setattr(
            request.user,
            f"{media_type}_enabled",
            media_type in media_types_checked,
        )

    # Only rewrite link toggles when this Preferences section was submitted.
    if "detail_links_form" in request.POST:
        detail_links_checked = set(request.POST.getlist("detail_link_checkboxes"))
        link_fields = {
            "imdb": "link_imdb_enabled",
            "wikidata": "link_wikidata_enabled",
            "letterboxd": "link_letterboxd_enabled",
            "tvdb": "link_tvdb_enabled",
            "trakt": "link_trakt_enabled",
            "port_hu": "link_port_hu_enabled",
        }
        known_link_keys = {key for key, _label in DETAIL_LINK_OPTIONS}
        for key, field in link_fields.items():
            if key in known_link_keys:
                setattr(request.user, field, key in detail_links_checked)

    if "recommendation_sources_form" in request.POST:
        rec_checked = set(request.POST.getlist("recommendation_source_checkboxes"))
        rec_fields = {
            "tmdb": "rec_tmdb_enabled",
            "imdb": "rec_imdb_enabled",
            "ai": "rec_ai_enabled",
        }
        known_rec_keys = {key for key, _label in RECOMMENDATION_SOURCE_OPTIONS}
        for key, field in rec_fields.items():
            if key in known_rec_keys:
                # AI stays off until a Gemini key is saved.
                if key == "ai" and not user_has_gemini_key(request.user):
                    setattr(request.user, field, False)
                else:
                    setattr(request.user, field, key in rec_checked)

    # Save changes and redirect
    request.user.save()
    messages.success(request, _("Settings updated."))

    return redirect("preferences")


@require_POST
def update_theme(request):
    """Save only the interface theme from the header switcher."""
    if request.user.is_demo and not settings.DEMO_MODE:
        return JsonResponse(
            {
                "ok": False,
                "error": _("This section is view-only for demo accounts."),
                "theme": request.user.theme,
            },
            status=403,
        )

    theme = request.POST.get("theme", "")
    if theme not in ThemeChoices.values:
        return JsonResponse(
            {
                "ok": False,
                "error": _("Could not save the theme."),
                "theme": request.user.theme,
            },
            status=400,
        )

    request.user.theme = theme
    request.user.save(update_fields=["theme"])
    return JsonResponse({"ok": True, "theme": theme})


@require_POST
def update_language(request):
    """Save only the interface language. Allowed for the public demo account."""
    language = request.POST.get("language", "")
    if language != LANGUAGE_AUTO and language not in LANGUAGE_CODES:
        messages.error(request, _("Could not save the language."))
    else:
        request.user.language = language
        request.user.save(update_fields=["language"])
        translation.activate(resolve_interface_language(request, language))

    candidate = request.META.get("HTTP_REFERER") or "/"
    if not url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        candidate = "/"
    return redirect(candidate)


@require_GET
def integrations(request):
    """Render the integrations settings page."""
    from lists.models import CustomList

    custom_lists = CustomList.objects.get_user_lists(request.user).order_by("name")
    watchlist_list_id = None
    try:
        watchlist_list_id = request.user.nuvio_account.watchlist_list_id
    except Exception:  # noqa: BLE001
        watchlist_list_id = None
    return render(
        request,
        "users/integrations.html",
        {
            "nuvio_custom_lists": custom_lists,
            "nuvio_watchlist_list_id": watchlist_list_id,
        },
    )


@require_GET
def import_data(request):
    """Render the import data settings page."""
    import_tasks = request.user.get_import_tasks()
    saved = nuvio.saved_login(request.user)
    return render(
        request,
        "users/import_data.html",
        {
            "import_tasks": import_tasks,
            "nuvio_email": saved["email"] if saved else "",
            "nuvio_profile_id": saved["profile_id"] if saved else 1,
            "nuvio_saved": saved is not None,
        },
    )


@require_GET
def export_data(request):
    """Render the export data settings page."""
    return render(request, "users/export_data.html")


@require_GET
def advanced(request):
    """Render the advanced settings page."""
    return render(request, "users/advanced.html")


@require_GET
def about(request):
    """Render the about page."""
    return render(request, "users/about.html", {"version": settings.VERSION})


@require_POST
def delete_import_schedule(request):
    """Delete an import schedule."""
    task_name = request.POST.get("task_name")
    try:
        task = PeriodicTask.objects.get(
            name=task_name,
            kwargs__contains=f'"user_id": {request.user.id}',
        )
        task.delete()
        messages.success(request, _("Import schedule deleted."))
    except PeriodicTask.DoesNotExist:
        messages.error(request, _("Import schedule not found."))
    return redirect("import_data")


@require_POST
def regenerate_token(request):
    """Regenerate the token for the user."""
    while True:
        try:
            request.user.regenerate_token()
            messages.success(request, _("Token regenerated successfully."))
            break
        except IntegrityError:
            continue
    return redirect("integrations")


@require_POST
def update_plex_usernames(request):
    """Update the Plex usernames for the user."""
    usernames = request.POST.get("plex_usernames", "")

    username_list = [u.strip() for u in usernames.split(",") if u.strip()]

    seen = set()
    deduplicated_usernames = [
        u for u in username_list if not (u in seen or seen.add(u))
    ]

    # Reconstruct with comma-space separation
    cleaned_usernames = ", ".join(deduplicated_usernames)

    if cleaned_usernames != request.user.plex_usernames:
        request.user.plex_usernames = cleaned_usernames
        request.user.save(update_fields=["plex_usernames"])
        messages.success(request, _("Plex usernames updated successfully"))

    return redirect("integrations")


@require_POST
def update_jellyfin_webhook_events(request):
    """Update optional Jellyfin webhook event handling for the user."""
    request.user.jellyfin_mark_played_enabled = (
        "jellyfin_mark_played_enabled" in request.POST
    )
    request.user.jellyfin_mark_unplayed_enabled = (
        "jellyfin_mark_unplayed_enabled" in request.POST
    )
    request.user.save(
        update_fields=[
            "jellyfin_mark_played_enabled",
            "jellyfin_mark_unplayed_enabled",
        ],
    )
    messages.success(request, _("Jellyfin webhook settings updated successfully"))

    return redirect("integrations")


@require_POST
def update_nuvio_sync_events(request):
    """Update optional Nuvio watch-history and library sync for the user."""
    from lists.models import CustomList

    request.user.nuvio_sync_mark_played_enabled = (
        "nuvio_sync_mark_played_enabled" in request.POST
    )
    request.user.nuvio_sync_mark_unplayed_enabled = (
        "nuvio_sync_mark_unplayed_enabled" in request.POST
    )
    request.user.nuvio_sync_library_enabled = (
        "nuvio_sync_library_enabled" in request.POST
    )
    request.user.save(
        update_fields=[
            "nuvio_sync_mark_played_enabled",
            "nuvio_sync_mark_unplayed_enabled",
            "nuvio_sync_library_enabled",
        ],
    )
    watchlist_raw = (request.POST.get("nuvio_watchlist_list_id") or "").strip()
    try:
        account = request.user.nuvio_account
    except Exception:  # noqa: BLE001
        account = None
    if account is not None:
        watchlist = None
        if watchlist_raw.isdigit():
            watchlist = (
                CustomList.objects.filter(
                    Q(owner=request.user) | Q(collaborators=request.user),
                    id=int(watchlist_raw),
                )
                .distinct()
                .first()
            )
        account.watchlist_list = watchlist
        if not request.user.nuvio_sync_library_enabled:
            account.library_bootstrapped = False
        account.save(update_fields=["watchlist_list", "library_bootstrapped"])
    if (
        request.user.nuvio_sync_mark_played_enabled
        or request.user.nuvio_sync_mark_unplayed_enabled
    ):
        from integrations.tasks import sync_nuvio_watch_history_for_user

        # Pull any pending Nuvio delta right away instead of waiting for beat.
        sync_nuvio_watch_history_for_user.delay(request.user.id)
    if request.user.nuvio_sync_library_enabled and account and account.watchlist_list_id:
        from integrations.tasks import sync_nuvio_library_for_user

        sync_nuvio_library_for_user.delay(request.user.id, bootstrap=True)
    messages.success(request, _("Nuvio sync settings updated successfully"))

    return redirect("integrations")


@require_POST
def clear_search_cache(request):
    """Clear all cached search entries."""
    deleted = cache.delete_pattern("search_*") or 0

    messages.success(
        request,
        ngettext(
            "Successfully cleared %(count)s search entry",
            "Successfully cleared %(count)s search entries",
            deleted,
        )
        % {"count": deleted},
    )
    logger.info(
        "Successfully cleared %s search entries",
        deleted,
    )

    return redirect("advanced")


@require_POST
def update_gemini_api_key(request):
    """Save or clear the user's Gemini API key for AI recommendations."""
    from integrations.imports.helpers import decrypt, encrypt

    if request.user.is_demo:
        messages.error(request, _("This section is view-only for demo accounts."))
        return redirect("integrations")

    if request.POST.get("action") == "clear":
        request.user.gemini_api_key = ""
        request.user.rec_ai_enabled = False
        request.user.save(update_fields=["gemini_api_key", "rec_ai_enabled"])
        messages.success(request, _("Gemini API key removed."))
        return redirect("/settings/integrations?tab=gemini")

    api_key = (request.POST.get("gemini_api_key") or "").strip()
    if not api_key and request.user.gemini_api_key:
        try:
            decrypt(request.user.gemini_api_key)
        except Exception:
            logger.exception("Could not read the saved Gemini key")
            messages.error(
                request,
                _("Enter a Gemini API key."),
            )
            return redirect("/settings/integrations?tab=gemini")
        messages.success(request, _("Gemini API key unchanged."))
        return redirect("/settings/integrations?tab=gemini")

    if not api_key:
        messages.error(request, _("Enter a Gemini API key."))
        return redirect("/settings/integrations?tab=gemini")

    request.user.gemini_api_key = encrypt(api_key)
    request.user.save(update_fields=["gemini_api_key"])
    messages.success(request, _("Gemini API key saved."))
    return redirect("/settings/integrations?tab=gemini")


@require_POST
def update_emby_live(request):
    """Save or clear the Emby server used for Now Watching."""
    from integrations.emby_live import (
        EmbyPollError,
        clear_connection,
        emby_identity_unchanged,
        lookup_emby_user,
        save_connection,
        validate_server_url,
    )
    from integrations.imports.helpers import decrypt

    if request.POST.get("action") == "clear":
        clear_connection(request.user)
        messages.success(request, _("Emby Now Watching disconnected"))
        return redirect("integrations")

    server_url = validate_server_url(request.POST.get("emby_server_url", ""))
    username = (request.POST.get("emby_username") or "").strip()
    api_key = (request.POST.get("emby_api_key") or "").strip()
    if not api_key and request.user.emby_api_key:
        try:
            api_key = decrypt(request.user.emby_api_key)
        except Exception:
            logger.exception("Could not read the saved Emby key")
            api_key = ""
    if not server_url or not username or not api_key:
        messages.error(
            request,
            _("Enter the Emby server address, user name, and API key."),
        )
        return redirect("integrations")
    if emby_identity_unchanged(request.user, server_url, username):
        emby_user_id = request.user.emby_user_id
        emby_user_name = request.user.emby_user_name
    else:
        try:
            match = lookup_emby_user(server_url, api_key, username)
        except EmbyPollError:
            logger.warning("Emby user lookup failed user=%s", request.user.id)
            messages.error(
                request,
                _("MediaTrail could not reach that Emby server."),
            )
            return redirect("integrations")
        if match is None:
            messages.error(
                request,
                _("That Emby user name did not match exactly one account."),
            )
            return redirect("integrations")
        emby_user_id, emby_user_name = match
    save_connection(
        request.user,
        server_url,
        api_key,
        emby_user_id,
        emby_user_name,
    )
    messages.success(request, _("Emby Now Watching saved"))
    return redirect("integrations")
