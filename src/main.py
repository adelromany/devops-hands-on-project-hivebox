"""Main application entrypoint for the HiveBox FastAPI service."""

from __future__ import annotations

import os
import shutil
from contextlib import asynccontextmanager

import psutil
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator

from src.services.cache import CacheService
from src.services.health import is_ready
from src.services.scheduler import start_scheduler
from src.services.sensebox import get_temperature as get_temperature_data
from src.services.storage import StorageService

load_dotenv()

storage = StorageService()
cache = CacheService()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """FastAPI lifespan handler used to start the background scheduler."""
    start_scheduler(storage, cache)
    yield


app = FastAPI(
    title="HiveBox",
    description="A sample API",
    version="1.0.0",
    lifespan=lifespan,
)

instrumentator = Instrumentator()
instrumentator.instrument(app).expose(
    app,
    endpoint="/prometheus",
    include_in_schema=False,
)


@app.get("/temperature")
async def temperature() -> dict[str, object]:
    """Return the average temperature of all recent SenseBoxes."""
    return await get_temperature_data(cache)


@app.get("/")
def root() -> dict[str, str]:
    """Return the root endpoint."""
    return {"message": "Welcome to HiveBox!"}


@app.get("/version")
def version() -> dict[str, str]:
    """Return the application version."""
    return {"version": app.version}


@app.get("/health")
def health() -> dict[str, str]:
    """Return the health status of the application."""
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> dict[str, object]:
    """Return basic system metrics."""
    load_1, load_5, load_15 = os.getloadavg()
    memory = psutil.virtual_memory()
    disk = shutil.disk_usage("/")

    return {
        "cpu": {
            "load_1min": round(load_1, 2),
            "load_5min": round(load_5, 2),
            "load_15min": round(load_15, 2),
            "usage_percent": psutil.cpu_percent(interval=1),
        },
        "memory": {
            "total_mb": round(memory.total / (1024 * 1024), 2),
            "used_mb": round(memory.used / (1024 * 1024), 2),
            "available_mb": round(memory.available / (1024 * 1024), 2),
            "usage_percent": memory.percent,
        },
        "disk": {
            "total_gb": round(disk.total / (1024**3), 2),
            "used_gb": round(disk.used / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
        },
    }


@app.get("/store")
async def store() -> dict[str, str]:
    """Upload the latest temperature payload to MinIO."""
    data = cache.get()
    if data is None:
        data = await get_temperature_data(cache)

    filename = await storage.upload(data)
    return {
        "status": "stored",
        "file": filename,
    }


@app.get("/readyz")
async def readyz() -> dict[str, str]:
    """Return the readiness status of the application."""
    if await is_ready():
        return {"status": "ready"}

    raise HTTPException(
        status_code=503,
        detail="Application is not ready",
    )
