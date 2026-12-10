from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, rate_limit_auth
from app.api.schemas import (
    AuthResponse,
    LoginRequest,
    RefreshResponse,
    RegisterRequest,
    UserResponse,
)
from app.core.config import get_settings
from app.database.models import UserModel
from app.database.session import get_db_session
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])
REFRESH_COOKIE_NAME = "refresh_token"


def _set_refresh_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path=f"{settings.API_V1_PREFIX}/auth",
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
)
async def register(
    payload: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> AuthResponse:
    user, access_token, refresh_token = await AuthService(session).register(
        email=payload.email, password=payload.password, name=payload.name
    )
    _set_refresh_cookie(response, refresh_token)
    return AuthResponse(user=UserResponse.model_validate(user), access_token=access_token)


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(rate_limit_auth)])
async def login(
    payload: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> AuthResponse:
    user, access_token, refresh_token = await AuthService(session).login(
        email=payload.email, password=payload.password
    )
    _set_refresh_cookie(response, refresh_token)
    return AuthResponse(user=UserResponse.model_validate(user), access_token=access_token)


@router.post("/refresh", response_model=RefreshResponse, dependencies=[Depends(rate_limit_auth)])
async def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    session: AsyncSession = Depends(get_db_session),
) -> RefreshResponse:
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token cookie.",
        )
    access_token, new_refresh = await AuthService(session).refresh(raw_refresh_token=refresh_token)
    _set_refresh_cookie(response, new_refresh)
    return RefreshResponse(access_token=access_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await AuthService(session).logout(raw_refresh_token=refresh_token)
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path=f"{get_settings().API_V1_PREFIX}/auth")


@router.get("/me", response_model=UserResponse)
async def me(current_user: UserModel = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)
