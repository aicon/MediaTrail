"""Demo mode writes, sponsor hiding, and the idempotent English seed."""

import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from app.demo_mode import READ_ONLY_CODE, DemoReadOnlyMiddleware
from app.demo_seed import DEMO_DEVICE_ID, DEMO_NOTE, seed_demo_data, tick_demo_playback
from app.models import LivePlayback, MediaTypes, Movie, TV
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


@override_settings(DEMO_SEED_DATA=True, DEMO_MODE=False, TMDB_API="")
class DemoSeedTests(TestCase):
    """The seed fills an English library and a living-room playback once."""

    def test_seed_is_idempotent_and_refreshes_dates(self):
        with patch("app.demo_seed._trending", return_value=[]):
            seed_demo_data()
            seed_demo_data()

        user = get_user_model().objects.get(username="demo")
        self.assertEqual(user.language, "en")
        self.assertTrue(self.client.login(username="demo", password="Demo-user-1!"))
        self.assertEqual(Movie.objects.filter(user=user, notes=DEMO_NOTE).count(), 4)
        self.assertEqual(TV.objects.filter(user=user, notes=DEMO_NOTE).count(), 4)
        self.assertEqual(
            Movie.objects.filter(user=user, notes=DEMO_NOTE).values("item").distinct().count(),
            4,
        )

        movie = Movie.objects.filter(user=user, notes=DEMO_NOTE).order_by("id").first()
        self.assertEqual(movie.item.title, "Fight Club")
        Movie.objects.filter(pk=movie.pk).update(
            end_date=timezone.now() - timedelta(days=200),
        )
        with patch("app.demo_seed._trending", return_value=[]):
            seed_demo_data()
        movie.refresh_from_db()
        self.assertGreater(movie.end_date, timezone.now() - timedelta(days=60))
        self.assertEqual(Movie.objects.filter(user=user, notes=DEMO_NOTE).count(), 4)

        playback = LivePlayback.objects.get(user=user, device_id=DEMO_DEVICE_ID)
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
