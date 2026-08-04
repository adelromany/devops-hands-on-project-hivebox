"""Caching service wrapping Valkey for HiveBox."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import valkey


class CacheService:
    """Valkey cache wrapper used by HiveBox."""

    def __init__(self) -> None:
        self.client = valkey.Valkey(
            host=os.getenv("VALKEY_HOST", "localhost"),
            port=int(os.getenv("VALKEY_PORT", 6379)),
            decode_responses=True,
        )
        self.key = "hivebox:temperature"
        self.timestamp_key = "hivebox:last_update"

    def save(self, data: dict[str, Any]) -> None:
        """Save temperature payload to the cache with a 5 minute TTL."""
        self.client.set(self.key, json.dumps(data), ex=300)
        self.client.set(
            self.timestamp_key,
            datetime.now(timezone.utc).isoformat(),
            ex=300,
        )

    def get(self) -> dict[str, Any] | None:
        """Return cached temperature payload if it exists."""
        value = self.client.get(self.key)
        if value is None:
            return None
        return json.loads(value)

    def last_update(self) -> datetime | None:
        """Return the timestamp of the last cached temperature payload."""
        timestamp = self.client.get(self.timestamp_key)
        if timestamp is None:
            return None
        return datetime.fromisoformat(timestamp)
