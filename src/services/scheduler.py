"""Scheduler module for HiveBox background storage jobs."""

from __future__ import annotations

import logging
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.services.cache import CacheService
from src.services.storage import StorageService

LOGGER = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


async def store_cached_temperature(
    storage: StorageService,
    cache: CacheService,
) -> None:
    """Store the latest cached temperature snapshot to MinIO."""
    cached_data = cache.get()
    if cached_data is None:
        return

    try:
        await storage.upload(cached_data)
    except Exception as exc:
        LOGGER.exception("Failed to store cached temperature snapshot: %s", exc)


def start_scheduler(storage: StorageService, cache: CacheService) -> None:
    """Start the APScheduler job for periodic snapshot storage."""
    if scheduler.running:
        return

    scheduler.add_job(
        store_cached_temperature,
        "interval",
        minutes=5,
        id="store_cached_temperature",
        replace_existing=True,
        args=[storage, cache],
    )
    scheduler.start()
