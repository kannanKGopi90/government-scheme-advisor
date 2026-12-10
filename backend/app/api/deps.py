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


async def rate_limit_auth(request: Request) -> None:
    """Limit auth attempts to 10 requests per minute per client IP."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:auth:{request.url.path}:{client_ip}"
    try:
        redis = get_redis_client()
        try:
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 60)
            if count > 10:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many authentication attempts. Please try again later.",
                )
        finally:
            await redis.aclose()
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning("Auth rate limiter bypassed (Redis unavailable): %s", exc)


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
