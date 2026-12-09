from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import UserProfileModel


class ProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_user_id(self, user_id: uuid.UUID) -> UserProfileModel | None:
        res = await self.session.execute(
            select(UserProfileModel).where(UserProfileModel.user_id == user_id)
        )
        return res.scalar_one_or_none()

    async def upsert(self, user_id: uuid.UUID, data: dict[str, Any]) -> UserProfileModel:
        profile = await self.get_by_user_id(user_id)
        if profile is None:
            profile = UserProfileModel(user_id=user_id, **data)
            self.session.add(profile)
        else:
            for key, value in data.items():
                setattr(profile, key, value)
        await self.session.flush()
        await self.session.refresh(profile)
        return profile
