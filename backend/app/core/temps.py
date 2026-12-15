"""Heure locale du Cameroun (UTC+1, sans heure d'été)."""

from datetime import UTC, date, datetime, time, timedelta, timezone

LOCAL_TZ = timezone(timedelta(hours=1), "WAT")


def today() -> date:
    return datetime.now(LOCAL_TZ).date()


def day_bounds(du: date | None, au: date | None) -> tuple[datetime | None, datetime | None]:
    """Période ``[du, au]`` en jours locaux, rendue en UTC avec une borne haute exclue."""

    def start(day: date) -> datetime:
        return datetime.combine(day, time.min, LOCAL_TZ).astimezone(UTC)

    return start(du) if du else None, start(au + timedelta(days=1)) if au else None
