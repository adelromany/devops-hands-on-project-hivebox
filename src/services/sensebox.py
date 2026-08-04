"""Shared SenseBox integration logic for HiveBox."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

BASE_URL = "https://api.opensensemap.org/boxes"
SENSEBOX_IDS = [
    os.getenv("SENSEBOX_ID_1"),
    os.getenv("SENSEBOX_ID_2"),
    os.getenv("SENSEBOX_ID_3"),
]


def _configured_sensebox_ids() -> list[str]:
    """Return configured SenseBox identifiers."""
    return [box_id for box_id in SENSEBOX_IDS if box_id]


async def fetch_sensebox(box_id: str) -> dict[str, Any]:
    """Fetch SenseBox data from OpenSenseMap."""
    if not box_id:
        raise ValueError("SenseBox ID must be configured")

    url = f"{BASE_URL}/{box_id}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


def _extract_temperature(data: dict[str, Any]) -> float | None:
    """Extract a valid temperature from a SenseBox payload."""
    sensors = data.get("sensors", [])
    for sensor in sensors:
        if sensor.get("title", "").casefold() != "temperatur":
            continue

        measurement = sensor.get("lastMeasurement")
        if not isinstance(measurement, dict):
            continue

        value = measurement.get("value")
        created_at = measurement.get("createdAt")
        if value is None or created_at is None:
            continue

        try:
            timestamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            continue

        if datetime.now(timezone.utc) - timestamp > timedelta(hours=1):
            continue

        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    return None


def calculate_temperature_status(average_temperature: float) -> str:
    """Return the human-friendly description for average temperature."""
    if average_temperature >= 37:
        return "too hot"
    if average_temperature <= 10:
        return "too cold"
    return "good"


async def collect_average_temperature() -> dict[str, Any]:
    """Fetch data from configured SenseBoxes and compute the average temperature."""
    configured_ids = _configured_sensebox_ids()
    temperatures: list[float] = []

    for box_id in configured_ids:
        try:
            data = await fetch_sensebox(box_id)
        except Exception:
            continue

        temperature = _extract_temperature(data)
        if temperature is None:
            continue
        temperatures.append(temperature)

    if not temperatures:
        raise RuntimeError("No recent temperature data found.")

    average_temperature = sum(temperatures) / len(temperatures)
    return {
        "average_temperature": round(average_temperature, 2),
        "boxes_used": len(temperatures),
        "status": calculate_temperature_status(average_temperature),
    }


async def get_temperature(cache: "CacheService") -> dict[str, Any]:
    """Return cached temperature payload or fresh data if needed."""
    cached_payload = cache.get()
    if cached_payload is not None:
        return cached_payload

    try:
        result = await collect_average_temperature()
    except Exception:
        if cached_payload is not None:
            return cached_payload
        raise

    cache.save(result)
    return result


async def calculate_unreachable_count() -> int:
    """Return the number of SenseBoxes that cannot be reached."""
    unreachable = 0
    for box_id in _configured_sensebox_ids():
        try:
            await fetch_sensebox(box_id)
        except Exception:
            unreachable += 1
    return unreachable


def configured_sensebox_count() -> int:
    """Return the number of configured SenseBoxes."""
    return len(_configured_sensebox_ids())
