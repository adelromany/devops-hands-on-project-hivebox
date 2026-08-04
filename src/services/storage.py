"""MinIO storage service for JSON snapshots."""

from __future__ import annotations

import io
import json
import os
import asyncio
from datetime import datetime, timezone
from typing import Any

from minio import Minio
from minio.error import S3Error


class StorageService:
    """Storage service that uploads JSON snapshots to MinIO."""

    def __init__(self) -> None:
        self.bucket = os.getenv("MINIO_BUCKET", "hivebox")
        self.client = Minio(
            endpoint=os.getenv("MINIO_ENDPOINT", "localhost:9000"),
            access_key=os.getenv("MINIO_ACCESS_KEY"),
            secret_key=os.getenv("MINIO_SECRET_KEY"),
            secure=False,
        )
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def _build_filename(self) -> str:
        """Build a timestamped snapshot filename."""
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ.json")

    def _upload(self, data: dict[str, Any]) -> str:
        """Upload a JSON snapshot to MinIO."""
        filename = self._build_filename()
        payload = json.dumps(data).encode("utf-8")
        try:
            self.client.put_object(
                bucket_name=self.bucket,
                object_name=filename,
                data=io.BytesIO(payload),
                length=len(payload),
                content_type="application/json",
            )
        except S3Error as exc:
            raise RuntimeError("Failed to upload snapshot to storage") from exc
        return filename

    async def upload(self, data: dict[str, Any]) -> str:
        """Upload snapshot data to MinIO in a thread-safe manner."""
        return await asyncio.to_thread(self._upload, data)
