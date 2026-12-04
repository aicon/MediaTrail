import logging
import os
import sys

from django.apps import AppConfig

logger = logging.getLogger(__name__)


class AppConfig(AppConfig):
    """Default app config."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "app"

    def ready(self):
        """Import signals and seed the demo account when that mode is on."""
        import app.signals  # noqa: F401, PLC0415

        from django.conf import settings

        from app.demo_mode import demo_seed_enabled

        if not demo_seed_enabled():
            return
        if any(
            command in sys.argv
            for command in ("migrate", "makemigrations", "test", "collectstatic", "shell")
        ):
            return
        if "runserver" in sys.argv and os.environ.get("RUN_MAIN") != "true":
            return
        from app.demo_seed import seed_demo_data

        try:
            if settings.DEMO_MODE:
                logger.info(
                    "DEMO_MODE: external sync stays off; demo catalog and playback still run",
                )
            seed_demo_data()
        except Exception:
            logger.exception("Demo seed failed")
