"""Demo mode writes, sponsor hiding, and the idempotent English seed."""

import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from app.demo_mode import READ_ONLY_CODE, DemoReadOnlyMiddleware
from app.demo_seed import DEMO_DEVICE_ID, DEMO_NOTE, seed_demo_data, tick_demo_playback
from app.models import Episode, LivePlayback, MediaTypes, Movie, Season, Status, TV
from app.playback_operations import purge_stale_live_playbacks


@override_settings(DEMO_MODE=True, DEMO_SEED_DATA=False)
class DemoReadOnlyTests(TestCase):
    """Writes are refused; login and logout stay open."""

    def test_post_is_read_only(self):
        response = self.client.post(reverse("source_offer"))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], READ_ONLY_CODE)

    def test_get_still_loads(self):
        response = self.client.get(reverse("source_offer"))
        self.assertEqual(response.status_code, 200)

    def test_login_and_logout_posts_are_allowed(self):
        middleware = DemoReadOnlyMiddleware(lambda request: HttpResponse("ok"))
        factory = RequestFactory()
        for path in ("/login/", "/accounts/login/", "/logout/", "/auth/refresh"):
            response = middleware(factory.post(path))
            self.assertEqual(response.status_code, 200, path)
        blocked = middleware(factory.post("/source/"))
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(json.loads(blocked.content)["code"], READ_ONLY_CODE)

    def test_login_form_is_prefilled(self):
        response = self.client.get(reverse("account_login"))
        self.assertContains(response, 'value="demo"')
        self.assertContains(response, 'value="Demo-user-1!"')
        self.assertContains(response, "Demo account:")
        self.assertContains(response, "Demo mode")

    def test_browser_save_redirects_with_a_notice(self):
        response = self.client.post(
            reverse("source_offer"),
            HTTP_ACCEPT="text/html",
        )
        self.assertEqual(response.status_code, 302)
        notices = [str(message) for message in get_messages(response.wsgi_request)]
        self.assertTrue(any("demo" in notice.lower() for notice in notices))

    def test_htmx_save_stays_json(self):
        response = self.client.post(
            reverse("source_offer"),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], READ_ONLY_CODE)

    def test_demo_visitor_can_change_language_and_theme(self):
        user = get_user_model().objects.create_user("demo", password="Demo-user-1!")
        user.is_demo = True
        user.language = "en"
        user.theme = "dark"
        user.save()
        self.client.force_login(user)

        home = self.client.get(reverse("home"))
        self.assertContains(home, "Demo mode")
        self.assertContains(home, 'name="language"')

        language = self.client.post(
            reverse("update_language"),
            {"language": "hu"},
            HTTP_REFERER="/",
        )
        self.assertRedirects(language, "/")
        user.refresh_from_db()
        self.assertEqual(user.language, "hu")

        theme = self.client.post(reverse("update_theme"), {"theme": "light"})
        self.assertEqual(theme.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.theme, "light")

@override_settings(DEMO_MODE=True)
class DemoSyncSkipTests(TestCase):
    """Provider import does not start while the instance is a read-only demo."""

    def test_import_media_is_skipped(self):
        from integrations.tasks import import_media

        message = import_media(lambda *args, **kwargs: None, "", 1, "new")
        self.assertIn("Demo mode", message)


class DemoSponsorTests(TestCase):
    """DISABLE_SPONZOR_URL hides the Ko-fi link and the line under it."""

    def test_sponsor_link_is_visible_by_default(self):
        response = self.client.get(reverse("source_offer"))
        self.assertContains(response, "ko-fi.com/aiconwg")

    @override_settings(DISABLE_SPONZOR_URL=True)
    def test_sponsor_link_can_be_hidden(self):
        response = self.client.get(reverse("source_offer"))
        self.assertNotContains(response, "ko-fi.com")
        self.assertNotContains(response, "Supports the MediaTrail maintainer.")

    def test_login_form_stays_empty_when_demo_mode_is_off(self):
        response = self.client.get(reverse("account_login"))
        self.assertNotContains(response, "Demo-user-1!")
        self.assertNotContains(response, "Demo account:")


@override_settings(DEMO_SEED_DATA=True, DEMO_MODE=False, TMDB_API="")
class DemoSeedTests(TestCase):
    """The seed fills an English library and a living-room playback once."""

    def test_seed_is_idempotent_and_refreshes_dates(self):
        with patch("app.demo_seed._trending", return_value=[]):
            seed_demo_data()
            seed_demo_data()

        user = get_user_model().objects.get(username="demo")
        self.assertEqual(user.language, "en")
        self.assertTrue(user.is_demo)
        self.assertTrue(self.client.login(username="demo", password="Demo-user-1!"))
        self.assertEqual(Movie.objects.filter(user=user, notes=DEMO_NOTE).count(), 11)
        self.assertEqual(TV.objects.filter(user=user, notes=DEMO_NOTE).count(), 15)
        self.assertEqual(
            Movie.objects.filter(user=user, status=Status.IN_PROGRESS.value).count(),
            6,
        )
        self.assertEqual(
            Movie.objects.filter(user=user, status=Status.PLANNING.value).count(),
            5,
        )
        self.assertEqual(
            Season.objects.filter(user=user, status=Status.IN_PROGRESS.value).count(),
            9,
        )
        self.assertEqual(
            Season.objects.filter(user=user, status=Status.PLANNING.value).count(),
            6,
        )
        self.assertEqual(
            Season.objects.get(user=user, item__title="Breaking Bad").status,
            Status.IN_PROGRESS.value,
        )
        self.assertEqual(
            Season.objects.get(user=user, item__title="The Office").status,
            Status.PLANNING.value,
        )
        breaking = Season.objects.get(user=user, item__title="Breaking Bad")
        self.assertEqual(breaking.progress, 6)
        self.assertEqual(Episode.objects.filter(related_season=breaking).count(), 6)

        home = self.client.get(reverse("home"))
        self.assertContains(home, "The Boys")
        self.assertContains(home, "The Office")
        self.assertNotContains(home, "Nothing is actively moving right now")

        watching = Movie.objects.get(user=user, item__title="Fight Club")
        Movie.objects.filter(pk=watching.pk).update(
            start_date=timezone.now() - timedelta(days=200),
        )
        with patch("app.demo_seed._trending", return_value=[]):
            seed_demo_data()
        watching.refresh_from_db()
        self.assertEqual(watching.status, Status.IN_PROGRESS.value)
        self.assertGreater(watching.start_date, timezone.now() - timedelta(days=60))
        self.assertEqual(Movie.objects.filter(user=user, notes=DEMO_NOTE).count(), 11)
        self.assertEqual(Episode.objects.filter(related_season=breaking).count(), 6)

        movie = Movie.objects.filter(user=user, notes=DEMO_NOTE).order_by("id").first()
        playback = LivePlayback.objects.get(user=user, device_id=DEMO_DEVICE_ID)
        self.assertEqual(movie.item.title, "Fight Club")
        self.assertEqual(playback.item_id, movie.item_id)
        self.assertEqual(playback.device_label, "Living room")
        self.assertEqual(playback.item.media_type, MediaTypes.MOVIE.value)

        before = playback.position_ms
        tick_demo_playback(user)
        playback.refresh_from_db()
        self.assertGreater(playback.position_ms, before)

        LivePlayback.objects.filter(pk=playback.pk).update(
            updated_at=timezone.now() - timedelta(days=2),
        )
        purge_stale_live_playbacks(user)
        self.assertTrue(
            LivePlayback.objects.filter(user=user, device_id=DEMO_DEVICE_ID).exists(),
        )
