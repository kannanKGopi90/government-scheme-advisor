from __future__ import annotations

import logging
import uuid

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.database.models import UserModel
from app.database.session import get_db_session
from app.domain.enums import UserRole
from app.repositories.user_repo import UserRepository
from app.workers.redis_queue import get_redis_client

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


async def _enforce_rate_limit(request: Request, *, bucket: str, max_requests: int) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:{bucket}:{client_ip}"
    try:
        redis = get_redis_client()
        try:
            async with redis.pipeline(transaction=True) as pipe:
                pipe.incr(key)
                pipe.expire(key, 60, nx=True)
                count, _ = await pipe.execute()
            if int(count) > max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please try again shortly.",
                )
        finally:
            await redis.aclose()
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning("Rate limiter bypassed (Redis unavailable): %s", exc)


async def rate_limit_auth(request: Request) -> None:
    """Limit auth attempts to 10 per minute per client IP."""
    await _enforce_rate_limit(request, bucket="auth", max_requests=10)


async def rate_limit_chat(request: Request) -> None:
    """Limit RAG chat requests to 20 per minute per client IP to protect Gemini quota."""
    await _enforce_rate_limit(request, bucket="chat", max_requests=20)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> UserModel:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials.",
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(str(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        ) from exc

    user = await UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )
    return user


async def require_admin(current_user: UserModel = Depends(get_current_user)) -> UserModel:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return current_user
