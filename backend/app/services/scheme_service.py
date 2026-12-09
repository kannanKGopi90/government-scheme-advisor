from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import SchemeModel
from app.repositories.scheme_repo import SchemeRepository


class SchemeService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = SchemeRepository(session)

    async def list_schemes(
        self,
        *,
        state: str | None = None,
        category: str | None = None,
        q: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[list[SchemeModel], int]:
        return await self.repo.list_schemes(
            state=state, category=category, q=q, page=page, limit=limit
        )

    async def get_scheme(self, scheme_id: uuid.UUID) -> SchemeModel:
        scheme = await self.repo.get_by_id(scheme_id)
        if scheme is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
        return scheme
