from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.repositories.qdrant_repo import get_qdrant_client
from app.workers.redis_queue import get_redis_client

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "scheme-advisor-api"}


@router.get("/health/ready")
async def readiness_check(
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    """Verify PostgreSQL, Redis, and Qdrant connectivity for production readiness."""
    checks: dict[str, str] = {}

    try:
        await session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["postgres"] = f"error: {exc}"

    try:
        redis = get_redis_client()
        try:
            await redis.ping()
            checks["redis"] = "ok"
        finally:
            await redis.aclose()
    except Exception as exc:  # noqa: BLE001
        checks["redis"] = f"error: {exc}"

    try:
        qdrant = get_qdrant_client()
        try:
            await qdrant.get_collections()
            checks["qdrant"] = "ok"
        finally:
            await qdrant.close()
    except Exception as exc:  # noqa: BLE001
        checks["qdrant"] = f"error: {exc}"

    if any(val != "ok" for val in checks.values()):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=checks,
        )

    return {"status": "ready", **checks}
