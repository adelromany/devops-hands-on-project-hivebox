"""Readiness probe logic for HiveBox."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.services.cache import CacheService
from src.services.sensebox import calculate_unreachable_count, configured_sensebox_count

cache = CacheService()


async def is_ready() -> bool:
    """Return True when HiveBox is ready to accept traffic."""
    configured_count = configured_sensebox_count()
    if configured_count == 0:
        return True

    failed = await calculate_unreachable_count()
    cache_time = cache.last_update()
    cache_old = (
        cache_time is None
        or datetime.now(timezone.utc) - cache_time > timedelta(minutes=5)
    )

    return not (failed > configured_count / 2 and cache_old)
