from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import RefreshTokenModel, UserModel
from app.domain.enums import UserRole


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> UserModel | None:
        res = await self.session.execute(select(UserModel).where(UserModel.email == email.lower()))
        return res.scalar_one_or_none()

    async def get_by_id(self, user_id: uuid.UUID) -> UserModel | None:
        res = await self.session.execute(select(UserModel).where(UserModel.id == user_id))
        return res.scalar_one_or_none()

    async def create_user(
        self, email: str, password_hash: str, role: UserRole = UserRole.CITIZEN
    ) -> UserModel:
        user = UserModel(email=email.lower(), password_hash=password_hash, role=role)
        self.session.add(user)
        await self.session.flush()
        return user

    async def store_refresh_token(
        self, user_id: uuid.UUID, token_hash: str, expires_at: datetime
    ) -> RefreshTokenModel:
        token = RefreshTokenModel(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.session.add(token)
        await self.session.flush()
        return token

    async def get_valid_refresh_token(self, token_hash: str, now: datetime) -> RefreshTokenModel | None:
        res = await self.session.execute(
            select(RefreshTokenModel).where(
                RefreshTokenModel.token_hash == token_hash,
                RefreshTokenModel.revoked_at.is_(None),
                RefreshTokenModel.expires_at > now,
            )
        )
        return res.scalar_one_or_none()

    async def revoke_refresh_token(self, token_hash: str, now: datetime) -> None:
        await self.session.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.token_hash == token_hash)
            .values(revoked_at=now)
        )
