from __future__ import annotations

import json
import uuid

import redis.asyncio as aioredis
from redis.exceptions import TimeoutError as RedisTimeoutError

from app.core.config import get_settings

INGESTION_QUEUE_KEY = "scheme_advisor:ingestion_queue"


def get_redis_client(*, socket_timeout: float | None = 5.0) -> aioredis.Redis:
    settings = get_settings()
    return aioredis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=5.0,
        socket_timeout=socket_timeout,
    )


async def enqueue_ingestion_job(document_id: uuid.UUID) -> None:
    client = get_redis_client()
    try:
        payload = json.dumps({"document_id": str(document_id)})
        await client.rpush(INGESTION_QUEUE_KEY, payload)
    finally:
        await client.aclose()


async def pop_ingestion_job(timeout_seconds: int = 5) -> uuid.UUID | None:
    client = get_redis_client(socket_timeout=float(timeout_seconds) + 10.0)
    try:
        item = await client.blpop(INGESTION_QUEUE_KEY, timeout=timeout_seconds)
        if not item:
            return None
        _, raw_payload = item
        data = json.loads(raw_payload)
        return uuid.UUID(data["document_id"])
    except RedisTimeoutError:
        return None
    finally:
        await client.aclose()


async def get_queue_depth() -> int:
    client = get_redis_client()
    try:
        return int(await client.llen(INGESTION_QUEUE_KEY))
    finally:
        await client.aclose()
