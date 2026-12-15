from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import EligibilityRecommendationModel, SchemeModel


class EligibilityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_active_schemes(self) -> list[SchemeModel]:
        res = await self.session.execute(
            select(SchemeModel).where(SchemeModel.is_active.is_(True))
        )
        return list(res.scalars().all())

    async def save_recommendation(
        self,
        *,
        user_id: uuid.UUID,
        profile_snapshot: dict[str, Any],
        recommended_schemes: list[dict[str, Any]],
    ) -> EligibilityRecommendationModel:
        rec = EligibilityRecommendationModel(
            user_id=user_id,
            profile_snapshot=profile_snapshot,
            recommended_schemes=recommended_schemes,
        )
        self.session.add(rec)
        await self.session.flush()
        return rec

    async def list_history(
        self, user_id: uuid.UUID, limit: int = 10
    ) -> list[EligibilityRecommendationModel]:
        res = await self.session.execute(
            select(EligibilityRecommendationModel)
            .where(EligibilityRecommendationModel.user_id == user_id)
            .order_by(EligibilityRecommendationModel.created_at.desc())
            .limit(limit)
        )
        return list(res.scalars().all())
