from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import SchemeModel


class SchemeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_schemes(
        self,
        *,
        state: str | None = None,
        category: str | None = None,
        q: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[list[SchemeModel], int]:
        stmt = select(SchemeModel).where(SchemeModel.is_active.is_(True))
        if state:
            stmt = stmt.where(or_(SchemeModel.state == state, SchemeModel.level == "central"))
        if category:
            stmt = stmt.where(SchemeModel.eligible_categories.any(category))
        if q:
            stmt = stmt.where(SchemeModel.title.ilike(f"%{q}%"))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = stmt.order_by(SchemeModel.created_at.desc()).offset((page - 1) * limit).limit(limit)
        items = list((await self.session.execute(stmt)).scalars().all())
        return items, total

    async def get_by_id(self, scheme_id: uuid.UUID) -> SchemeModel | None:
        res = await self.session.execute(select(SchemeModel).where(SchemeModel.id == scheme_id))
        return res.scalar_one_or_none()
