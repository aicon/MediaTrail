"""Idempotent demo account, watched titles, and a simulated Now Watching strip.

Run at startup when ``DEMO_MODE`` or ``DEMO_SEED_DATA`` is true. A second
run does not duplicate the user or the library rows. It does set the demo
user's password to ``DEMO_PASSWORD``, keeps the interface in English, moves
existing watch dates into the last 60 days, and keeps one playback session
alive so the Now Watching strip stays on screen.

Titles come from TMDB's weekly trending lists in English. If that request
fails, a small built-in English catalog is used instead. Later starts do
not ask TMDB again.
"""

import logging
from datetime import timedelta

import requests
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from app.models import (
    Item,
    LivePlayback,
    LivePlaybackStatus,
    MediaTypes,
    Movie,
    Sources,
    Status,
    TV,
)

logger = logging.getLogger(__name__)

DEMO_NOTE = "mediatrail-demo"
DEMO_DEVICE_ID = "demo-tv"
DEMO_DEVICE_LABEL = "Living room"
_WINDOW_DAYS = 60
_CATALOG_SIZE = 4
_PLAYBACK_DURATION_MS = 7_200_000
_PLAYBACK_START_MS = 2_400_000

# Stable English titles used when trending cannot be loaded.
_FALLBACK_MOVIES = (
    {
        "media_id": "550",
        "title": "Fight Club",
        "image": "https://image.tmdb.org/t/p/w500/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg",
        "year": "1999",
    },
    {
        "media_id": "27205",
        "title": "Inception",
        "image": "https://image.tmdb.org/t/p/w500/edv5CZvWj09upOsy2Y6IwDhK8bt.jpg",
        "year": "2010",
    },
    {
        "media_id": "157336",
        "title": "Interstellar",
        "image": "https://image.tmdb.org/t/p/w500/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg",
        "year": "2014",
    },
    {
        "media_id": "603",
        "title": "The Matrix",
        "image": "https://image.tmdb.org/t/p/w500/f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg",
        "year": "1999",
    },
)
_FALLBACK_SERIES = (
    {
        "media_id": "1396",
        "title": "Breaking Bad",
        "image": "https://image.tmdb.org/t/p/w500/ztkUQFLlC19CCMYHW9o1zWhJRNq.jpg",
        "year": "2008",
    },
    {
        "media_id": "1399",
        "title": "Game of Thrones",
        "image": "https://image.tmdb.org/t/p/w500/1XS1oqL89opfnbLl8WnZY1O1uJx.jpg",
        "year": "2011",
    },
    {
        "media_id": "66732",
        "title": "Stranger Things",
        "image": "https://image.tmdb.org/t/p/w500/49WJfeN0moxb9IPfGn8AIqMGskD.jpg",
        "year": "2016",
    },
    {
        "media_id": "94605",
        "title": "Arcane",
        "image": "https://image.tmdb.org/t/p/w500/fqldf2t8ztc9aiwn3k6mlX3UVeZ.jpg",
        "year": "2021",
    },
)


def seed_demo_data():
    """Create the demo account and sample library, then refresh watch dates."""
    with transaction.atomic():
        user = _ensure_user()
        if not _demo_rows(user).exists():
            movies = _catalog("movie", _FALLBACK_MOVIES)
            series = _catalog("tv", _FALLBACK_SERIES)
            _create_movies(user, movies)
            _create_series(user, series)
            logger.info(
                "Seeded demo library for %s (%s movies, %s series)",
                user.username,
                len(movies),
                len(series),
            )
        _refresh_dates(user)
        _ensure_playback(user)
    logger.info("Demo account %s is ready", settings.DEMO_USERNAME)


def tick_demo_playback(user):
    """Advance the simulated living-room session so the strip keeps moving."""
    if not _is_demo_user(user):
        return
    playback = LivePlayback.objects.filter(
        user=user,
        device_id=DEMO_DEVICE_ID,
    ).first()
    if playback is None:
        return
    duration = playback.duration_ms or _PLAYBACK_DURATION_MS
    nxt = playback.position_ms + 15_000
    if nxt > int(duration * 0.8):
        nxt = int(duration * 0.2)
    playback.position_ms = nxt
    playback.status = LivePlaybackStatus.WATCHING
    playback.save(update_fields=["position_ms", "status", "updated_at"])


def _is_demo_user(user):
    if not (settings.DEMO_MODE or settings.DEMO_SEED_DATA):
        return False
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    return user.username == settings.DEMO_USERNAME


def _ensure_user():
    """Return the demo user, creating it and forcing English plus the published password."""
    user_model = _user_model()
    username = settings.DEMO_USERNAME
    user = user_model.objects.filter(username=username).first()
    if user is None:
        user = user_model.objects.create_user(
            username=username,
            password=settings.DEMO_PASSWORD,
        )
        logger.info("Created demo user %s", username)
    user.language = "en"
    user.set_password(settings.DEMO_PASSWORD)
    user.save(update_fields=["language", "password"])
    return user


def _user_model():
    from django.contrib.auth import get_user_model

    return get_user_model()


def _demo_rows(user):
    return Movie.objects.filter(user=user, notes=DEMO_NOTE)


def _catalog(kind, fallback):
    """English trending titles, or the built-in list when TMDB is unreachable."""
    live = _trending(kind)
    if len(live) >= _CATALOG_SIZE:
        return live[:_CATALOG_SIZE]
    seen = {row["media_id"] for row in live}
    for row in fallback:
        if row["media_id"] not in seen:
            live.append(row)
            seen.add(row["media_id"])
        if len(live) >= _CATALOG_SIZE:
            break
    return live


def _trending(kind):
    if not settings.TMDB_API:
        return []
    try:
        response = requests.get(
            f"https://api.themoviedb.org/3/trending/{kind}/week",
            params={"api_key": settings.TMDB_API, "language": "en-US"},
            timeout=8,
        )
        response.raise_for_status()
    except requests.RequestException:
        logger.warning("Demo trending %s lookup failed", kind, exc_info=True)
        return []
    rows = []
    for media in response.json().get("results") or []:
        poster = media.get("poster_path")
        title = media.get("title") or media.get("name")
        if not poster or not title or not media.get("id"):
            continue
        aired = media.get("release_date") or media.get("first_air_date") or ""
        rows.append(
            {
                "media_id": str(media["id"]),
                "title": title,
                "image": f"https://image.tmdb.org/t/p/w500{poster}",
                "year": aired[:4],
            },
        )
        if len(rows) >= _CATALOG_SIZE:
            break
    return rows


def _item(media_type, row):
    item = Item.objects.filter(
        media_id=row["media_id"],
        source=Sources.TMDB.value,
        media_type=media_type,
        season_number__isnull=True,
        episode_number__isnull=True,
    ).first()
    if item is not None:
        return item
    return Item.objects.create(
        media_id=row["media_id"],
        source=Sources.TMDB.value,
        media_type=media_type,
        title=row["title"],
        image=row["image"],
    )


def _create_movies(user, rows):
    now = timezone.now().replace(second=0, microsecond=0)
    for index, row in enumerate(rows):
        item = _item(MediaTypes.MOVIE.value, row)
        if Movie.objects.filter(user=user, item=item, notes=DEMO_NOTE).exists():
            continue
        end = now - timedelta(days=2 + index * 6)
        movie = Movie(
            item=item,
            user=user,
            status=Status.COMPLETED.value,
            progress=1,
            score=8,
            start_date=end - timedelta(days=1),
            end_date=end,
            notes=DEMO_NOTE,
        )
        models.Model.save(movie)


def _create_series(user, rows):
    for row in rows:
        item = _item(MediaTypes.TV.value, row)
        if TV.objects.filter(user=user, item=item, notes=DEMO_NOTE).exists():
            continue
        show = TV(
            item=item,
            user=user,
            status=Status.COMPLETED.value,
            notes=DEMO_NOTE,
        )
        models.Model.save(show)


def _refresh_dates(user):
    """Slide existing demo watches into the last 60 days without adding rows."""
    now = timezone.now().replace(second=0, microsecond=0)
    movies = list(_demo_rows(user).order_by("id"))
    for index, movie in enumerate(movies):
        end = now - timedelta(days=min(_WINDOW_DAYS - 1, 2 + index * 6))
        Movie.objects.filter(pk=movie.pk).update(
            start_date=end - timedelta(days=1),
            end_date=end,
            status=Status.COMPLETED.value,
        )


def _ensure_playback(user):
    """Keep one English movie playing on the living-room strip."""
    movie = _demo_rows(user).select_related("item").order_by("id").first()
    if movie is None:
        return
    item = movie.item
    year = ""
    playback, created = LivePlayback.objects.get_or_create(
        user=user,
        device_id=DEMO_DEVICE_ID,
        defaults={
            "item": item,
            "device_label": DEMO_DEVICE_LABEL,
            "position_ms": _PLAYBACK_START_MS,
            "duration_ms": _PLAYBACK_DURATION_MS,
            "status": LivePlaybackStatus.WATCHING,
            "year": year,
            "poster_image": item.image,
        },
    )
    if created:
        return
    playback.item = item
    playback.device_label = DEMO_DEVICE_LABEL
    playback.duration_ms = _PLAYBACK_DURATION_MS
    playback.status = LivePlaybackStatus.WATCHING
    playback.poster_image = item.image
    if playback.position_ms <= 0 or playback.position_ms >= _PLAYBACK_DURATION_MS:
        playback.position_ms = _PLAYBACK_START_MS
    playback.save()
