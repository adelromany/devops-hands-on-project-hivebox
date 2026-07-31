"""the main module for the HiveBox FastAPI application."""
import os
import shutil
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
import psutil
from fastapi import FastAPI, HTTPException
import httpx
from prometheus_fastapi_instrumentator import Instrumentator


app = FastAPI(
    title="HiveBox",
    description="A sample API",
    version="1.0.0",
)
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(
    app,
    endpoint="/prometheus",
    include_in_schema=False,
)
load_dotenv()

SENSEBOX_IDS = [
    os.getenv("SENSEBOX_ID_1"),
    os.getenv("SENSEBOX_ID_2"),
    os.getenv("SENSEBOX_ID_3"),
]

BASE_URL = "https://api.opensensemap.org/boxes"


async def fetch_sensebox(box_id: str) -> dict:
    """Fetch SenseBox data from the OpenSenseMap API."""
    url = f"{BASE_URL}/{box_id}"

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


@app.get("/temperature")
async def get_temperature():
    """Return the average temperature of all recent SenseBoxes."""

    temperatures = []

    for box_id in SENSEBOX_IDS:
        data = await fetch_sensebox(box_id)

        sensor = next(
            (s for s in data["sensors"] if s["title"] == "Temperatur"),
            None,
        )

        if sensor is None:
            continue

        measurement = sensor["lastMeasurement"]

        timestamp = datetime.fromisoformat(
            measurement["createdAt"].replace("Z", "+00:00")
        )

        if datetime.now(timezone.utc) - timestamp > timedelta(hours=1):
            continue

        temperatures.append(float(measurement["value"]))

    if not temperatures:
        raise HTTPException(
            status_code=404,
            detail="No recent temperature data found.",
        )

    average_temperature = sum(temperatures) / len(temperatures)
    status: str
    if average_temperature >= 37:
        status = "too hot"
    elif average_temperature <= 10:
        status = "too cold"
    else:
        status = "good"

    print(temperatures)

    return {
        "average_temperature": round(average_temperature, 2),
        "boxes_used": len(temperatures),
        "Status": status,
    }


@app.get("/")
def root():
    """Return the root endpoint."""
    return {"message": "Welcome to HiveBox!"}


@app.get("/version")
def version():
    """Return the application version."""
    return {"version": app.version}


@app.get("/health")
def health():
    """Return the health status of the application."""
    return {"status": "ok"}

@app.get("/metrics")
def metrics():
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
