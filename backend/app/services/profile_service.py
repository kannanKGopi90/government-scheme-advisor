from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import UserProfileModel
from app.repositories.profile_repo import ProfileRepository


class ProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = ProfileRepository(session)

    async def get_profile(self, user_id: uuid.UUID) -> UserProfileModel:
        profile = await self.repo.get_by_user_id(user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found.",
            )
        return profile

    async def update_profile(self, user_id: uuid.UUID, payload: dict[str, Any]) -> UserProfileModel:
        clean_data = {k: v for k, v in payload.items() if v is not None}
        profile = await self.repo.upsert(user_id, clean_data)
        await self.session.commit()
        return profile
