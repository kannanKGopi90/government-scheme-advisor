from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.database.models import UserModel
from app.domain.enums import UserRole
from app.repositories.profile_repo import ProfileRepository
from app.repositories.user_repo import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.profile_repo = ProfileRepository(session)
        self.settings = get_settings()

    async def register(
        self, *, email: str, password: str, name: str
    ) -> tuple[UserModel, str, str]:
        existing = await self.user_repo.get_by_email(email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user = await self.user_repo.create_user(
            email=email,
            password_hash=hash_password(password),
            role=UserRole.CITIZEN,
        )
        await self.profile_repo.upsert(user.id, {"name": name})
        access_token, refresh_token = await self._issue_token_pair(user)
        await self.session.commit()
        return user, access_token, refresh_token

    async def login(self, *, email: str, password: str) -> tuple[UserModel, str, str]:
        user = await self.user_repo.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated.",
            )

        access_token, refresh_token = await self._issue_token_pair(user)
        await self.session.commit()
        return user, access_token, refresh_token

    async def refresh(self, *, raw_refresh_token: str) -> tuple[str, str]:
        now = datetime.now(UTC)
        token_hash = hash_refresh_token(raw_refresh_token)
        stored = await self.user_repo.get_valid_refresh_token(token_hash, now)
        if stored is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        user = await self.user_repo.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account unavailable.",
            )

        await self.user_repo.revoke_refresh_token(token_hash, now)
        access_token, new_refresh_token = await self._issue_token_pair(user)
        await self.session.commit()
        return access_token, new_refresh_token

    async def logout(self, *, raw_refresh_token: str | None) -> None:
        if raw_refresh_token:
            await self.user_repo.revoke_refresh_token(
                hash_refresh_token(raw_refresh_token), datetime.now(UTC)
            )
            await self.session.commit()

    async def _issue_token_pair(self, user: UserModel) -> tuple[str, str]:
        access_token = create_access_token(str(user.id), user.role.value)
        raw_refresh = generate_refresh_token()
        expires_at = datetime.now(UTC) + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)
        await self.user_repo.store_refresh_token(
            user.id, hash_refresh_token(raw_refresh), expires_at
        )
        return access_token, raw_refresh
