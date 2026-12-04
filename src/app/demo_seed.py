"""Idempotent demo account, watched titles, and a simulated Now Watching strip.

Run at startup when ``DEMO_MODE`` or ``DEMO_SEED_DATA`` is true. A second
run does not duplicate the user or the library rows. It does set the demo
user's password to ``DEMO_PASSWORD``, keeps the interface in English, and
keeps one playback session alive so the Now Watching strip stays on screen.
The home page lists 9 in-progress TV seasons and 6 in-progress movies, plus
6 series and 5 movies in Planning. In-progress seasons already have watched
episodes. A later start adds any missing titles and refreshes the dates.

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
    Episode,
    Item,
    LivePlayback,
    LivePlaybackStatus,
    MediaTypes,
    Movie,
    Season,
    Sources,
    Status,
    TV,
)

logger = logging.getLogger(__name__)

DEMO_NOTE = "mediatrail-demo"
DEMO_DEVICE_ID = "demo-tv"
DEMO_DEVICE_LABEL = "Living room"
_WINDOW_DAYS = 60
_PLAYBACK_DURATION_MS = 7_200_000
_PLAYBACK_START_MS = 2_400_000
# Home only lists In Progress and Planning. Extra rows stay completed.
_MOVIE_ROLES = ("in_progress",) * 6 + ("planning",) * 5
_SERIES_ROLES = ("in_progress",) * 9 + ("planning",) * 6
# Watched episodes on season 1, then a mid-episode resume for the home bar.
_SERIES_WATCHED = (6, 3, 8, 4, 2, 10, 5, 7, 1) + (0,) * 6
_EPISODE_MS = 3_600_000
_RESUME_RATIO = (0.45, 0.2, 0.7, 0.35, 0.55, 0.15, 0.8, 0.3, 0.6)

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
    {
        "media_id": "155",
        "title": "The Dark Knight",
        "image": "https://image.tmdb.org/t/p/w500/qJ2tW6WMUDux911r6m7haRef0WH.jpg",
        "year": "2008",
    },
    {
        "media_id": "680",
        "title": "Pulp Fiction",
        "image": "https://image.tmdb.org/t/p/w500/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg",
        "year": "1994",
    },
    {
        "media_id": "13",
        "title": "Forrest Gump",
        "image": "https://image.tmdb.org/t/p/w500/arw2vcBveWOVZr6pxd9XTd1TdQa.jpg",
        "year": "1994",
    },
    {
        "media_id": "278",
        "title": "The Shawshank Redemption",
        "image": "https://image.tmdb.org/t/p/w500/9cqNxx0GxF0bflZmeSMuL5tnGzr.jpg",
        "year": "1994",
    },
    {
        "media_id": "238",
        "title": "The Godfather",
        "image": "https://image.tmdb.org/t/p/w500/3bhkrj58Vtu7enYsRolD1fZdja1.jpg",
        "year": "1972",
    },
    {
        "media_id": "424",
        "title": "Schindler's List",
        "image": "https://image.tmdb.org/t/p/w500/sF1U4EUQS8YHUYjNl3pMGNIQyr0.jpg",
        "year": "1993",
    },
    {
        "media_id": "496243",
        "title": "Parasite",
        "image": "https://image.tmdb.org/t/p/w500/7IiTTgloJzvGI1TAYymCfbfl3vT.jpg",
        "year": "2019",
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
    {
        "media_id": "1398",
        "title": "The Sopranos",
        "image": "https://image.tmdb.org/t/p/w500/rTc7ZXdroqjkKivFPvCPX0Ru7uw.jpg",
        "year": "1999",
    },
    {
        "media_id": "1438",
        "title": "The Wire",
        "image": "https://image.tmdb.org/t/p/w500/4lbclFySvugI51fwsyxBTOm4DqK.jpg",
        "year": "2002",
    },
    {
        "media_id": "19885",
        "title": "Sherlock",
        "image": "https://image.tmdb.org/t/p/w500/7WTsnHkbA0FaG6R9twfFde0I9hl.jpg",
        "year": "2010",
    },
    {
        "media_id": "87108",
        "title": "Chernobyl",
        "image": "https://image.tmdb.org/t/p/w500/hlLXt2tOPT6RRnjiUmoxyG1LTFi.jpg",
        "year": "2019",
    },
    {
        "media_id": "76479",
        "title": "The Boys",
        "image": "https://image.tmdb.org/t/p/w500/2zmTngn1tYC1AvfnrFLhxe1YwNh.jpg",
        "year": "2019",
    },
    {
        "media_id": "2316",
        "title": "The Office",
        "image": "https://image.tmdb.org/t/p/w500/7DJKHzAi83BmQrWLrYYOqcoKfhR.jpg",
        "year": "2005",
    },
    {
        "media_id": "70523",
        "title": "Dark",
        "image": "https://image.tmdb.org/t/p/w500/apbrbWs8M9lyOpJYU5WXrpFbk1Z.jpg",
        "year": "2017",
    },
    {
        "media_id": "94997",
        "title": "House of the Dragon",
        "image": "https://image.tmdb.org/t/p/w500/1X4h40fcB4WWUmIBK0auT4zRBAV.jpg",
        "year": "2022",
    },
    {
        "media_id": "100088",
        "title": "The Last of Us",
        "image": "https://image.tmdb.org/t/p/w500/uKvVjHNqB5VmOrdxqAt2F7J78ED.jpg",
        "year": "2023",
    },
    {
        "media_id": "119051",
        "title": "Wednesday",
        "image": "https://image.tmdb.org/t/p/w500/9PFonBhy4cQy7Jz20NpMygczOkv.jpg",
        "year": "2022",
    },
    {
        "media_id": "82856",
        "title": "The Mandalorian",
        "image": "https://image.tmdb.org/t/p/w500/sWgBv7LV2PRoQgkxwlibdGXKz1S.jpg",
        "year": "2019",
    },
)


def seed_demo_data():
    """Create the demo account and sample library, then refresh watch dates."""
    with transaction.atomic():
        user = _ensure_user()
        movie_count = _demo_rows(user).count()
        series_count = TV.objects.filter(user=user, notes=DEMO_NOTE).count()
        if movie_count < len(_FALLBACK_MOVIES) or series_count < len(_FALLBACK_SERIES):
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
        _shape_library(user)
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
    user.is_demo = True
    user.set_password(settings.DEMO_PASSWORD)
    user.save(update_fields=["language", "password", "is_demo"])
    return user


def _user_model():
    from django.contrib.auth import get_user_model

    return get_user_model()


def _demo_rows(user):
    return Movie.objects.filter(user=user, notes=DEMO_NOTE)


def _catalog(kind, fallback):
    """English trending titles, or the built-in list when TMDB is unreachable."""
    target = len(fallback)
    live = list(_trending(kind, target))
    if len(live) >= target:
        return live[:target]
    seen = {row["media_id"] for row in live}
    for row in fallback:
        if row["media_id"] not in seen:
            live.append(row)
            seen.add(row["media_id"])
        if len(live) >= target:
            break
    return live


def _trending(kind, limit):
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
        if len(rows) >= limit:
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


def _shape_library(user):
    """Put series and movies on the home page, and keep completed watches recent."""
    now = timezone.now().replace(second=0, microsecond=0)
    movies = list(_demo_rows(user).order_by("id"))
    for index, movie in enumerate(movies):
        role = _MOVIE_ROLES[index] if index < len(_MOVIE_ROLES) else "completed"
        _apply_movie_role(movie, role, index, now)
    shows = list(
        TV.objects.filter(user=user, notes=DEMO_NOTE).select_related("item").order_by("id"),
    )
    for index, show in enumerate(shows):
        role = _SERIES_ROLES[index] if index < len(_SERIES_ROLES) else "in_progress"
        watched = _SERIES_WATCHED[index] if index < len(_SERIES_WATCHED) else 4
        _apply_show_role(user, show, role, watched, index, now)


def _apply_movie_role(movie, role, index, now):
    if role == "planning":
        Movie.objects.filter(pk=movie.pk).update(
            status=Status.PLANNING.value,
            progress=0,
            start_date=None,
            end_date=None,
            resume_position_ms=None,
            resume_duration_ms=None,
            resume_updated_at=None,
        )
        return
    if role == "in_progress":
        ratio = _RESUME_RATIO[index % len(_RESUME_RATIO)]
        Movie.objects.filter(pk=movie.pk).update(
            status=Status.IN_PROGRESS.value,
            progress=0,
            start_date=now - timedelta(days=min(_WINDOW_DAYS - 1, 1 + index)),
            end_date=None,
            resume_position_ms=int(_EPISODE_MS * ratio),
            resume_duration_ms=_EPISODE_MS,
            resume_updated_at=now,
        )
        return
    end = now - timedelta(days=min(_WINDOW_DAYS - 1, 2 + index * 6))
    Movie.objects.filter(pk=movie.pk).update(
        status=Status.COMPLETED.value,
        progress=1,
        start_date=end - timedelta(days=1),
        end_date=end,
        resume_position_ms=None,
        resume_duration_ms=None,
        resume_updated_at=None,
    )


def _apply_show_role(user, show, role, watched, index, now):
    season = _ensure_season(user, show)
    if role == "planning":
        Season.objects.filter(pk=season.pk).update(
            status=Status.PLANNING.value,
            resume_episode_number=None,
            resume_position_ms=None,
            resume_duration_ms=None,
            resume_updated_at=None,
        )
        TV.objects.filter(pk=show.pk).update(status=Status.PLANNING.value)
        return
    _ensure_watched_episodes(season, show.item, watched, index, now)
    ratio = _RESUME_RATIO[index % len(_RESUME_RATIO)]
    Season.objects.filter(pk=season.pk).update(
        status=Status.IN_PROGRESS.value,
        resume_episode_number=watched + 1,
        resume_position_ms=int(_EPISODE_MS * ratio),
        resume_duration_ms=_EPISODE_MS,
        resume_updated_at=now,
    )
    TV.objects.filter(pk=show.pk).update(status=Status.IN_PROGRESS.value)


def _ensure_season(user, show):
    item = _child_item(show.item, MediaTypes.SEASON.value, 1, None)
    season = Season.objects.filter(user=user, item=item).first()
    if season is not None:
        return season
    season = Season(
        item=item,
        user=user,
        related_tv=show,
        status=Status.IN_PROGRESS.value,
        notes=DEMO_NOTE,
    )
    models.Model.save(season)
    return season


def _ensure_watched_episodes(season, tv_item, watched, index, now):
    for number in range(1, watched + 1):
        item = _child_item(tv_item, MediaTypes.EPISODE.value, 1, number)
        episode = Episode.objects.filter(related_season=season, item=item).first()
        end = now - timedelta(days=min(_WINDOW_DAYS - 1, max(watched - number, 0)))
        if episode is None:
            episode = Episode(
                item=item,
                related_season=season,
                end_date=end,
                notes=DEMO_NOTE,
            )
            models.Model.save(episode)
            continue
        Episode.objects.filter(pk=episode.pk).update(end_date=end)


def _child_item(tv_item, media_type, season_number, episode_number):
    lookup = {
        "media_id": tv_item.media_id,
        "source": tv_item.source,
        "media_type": media_type,
        "season_number": season_number,
    }
    if episode_number is None:
        lookup["episode_number__isnull"] = True
        title = tv_item.title
    else:
        lookup["episode_number"] = episode_number
        title = f"{tv_item.title} E{episode_number}"
    item = Item.objects.filter(**lookup).first()
    if item is not None:
        return item
    return Item.objects.create(
        media_id=tv_item.media_id,
        source=tv_item.source,
        media_type=media_type,
        title=title,
        image=tv_item.image,
        season_number=season_number,
        episode_number=episode_number,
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
