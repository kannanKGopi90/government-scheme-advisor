from __future__ import annotations

import asyncio
from pathlib import Path

import boto3

from app.core.config import get_settings


class StorageService:
    """Stores and retrieves raw scheme PDFs using S3/R2 or local disk fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def _use_s3(self) -> bool:
        return (
            self.settings.STORAGE_BACKEND == "s3"
            and bool(self.settings.S3_ACCESS_KEY_ID)
            and bool(self.settings.S3_SECRET_ACCESS_KEY)
        )

    def _s3_client(self):
        return boto3.client(
            "s3",
            endpoint_url=self.settings.S3_ENDPOINT_URL or None,
            aws_access_key_id=self.settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=self.settings.S3_SECRET_ACCESS_KEY,
        )

    def _safe_local_path(self, key: str) -> Path:
        base_dir = Path(self.settings.LOCAL_STORAGE_DIR).resolve()
        target = (base_dir / key).resolve()
        if not target.is_relative_to(base_dir):
            raise ValueError("Invalid storage key: path traversal detected.")
        return target

    async def put_bytes(self, key: str, data: bytes, content_type: str = "application/pdf") -> str:
        if self._use_s3:
            client = self._s3_client()
            await asyncio.to_thread(
                client.put_object,
                Bucket=self.settings.S3_BUCKET_NAME,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
            return key

        target = self._safe_local_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(target.write_bytes, data)
        return key

    async def get_bytes(self, key: str) -> bytes:
        if self._use_s3:
            client = self._s3_client()
            resp = await asyncio.to_thread(
                client.get_object,
                Bucket=self.settings.S3_BUCKET_NAME,
                Key=key,
            )
            return await asyncio.to_thread(resp["Body"].read)

        target = self._safe_local_path(key)
        return await asyncio.to_thread(target.read_bytes)

    async def delete(self, key: str) -> None:
        if self._use_s3:
            client = self._s3_client()
            await asyncio.to_thread(
                client.delete_object,
                Bucket=self.settings.S3_BUCKET_NAME,
                Key=key,
            )
            return

        target = self._safe_local_path(key)
        if target.exists():
            await asyncio.to_thread(target.unlink)

