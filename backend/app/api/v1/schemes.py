from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas import SchemeListResponse, SchemeResponse
from app.database.models import UserModel
from app.database.session import get_db_session
from app.services.scheme_service import SchemeService

router = APIRouter(prefix="/schemes", tags=["Schemes"])


@router.get("", response_model=SchemeListResponse)
async def list_schemes(
    state: str | None = Query(default=None),
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    _: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> SchemeListResponse:
    items, total = await SchemeService(session).list_schemes(
        state=state, category=category, q=q, page=page, limit=limit
    )
    return SchemeListResponse(
        items=[SchemeResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/{scheme_id}", response_model=SchemeResponse)
async def get_scheme(
    scheme_id: uuid.UUID,
    _: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> SchemeResponse:
    scheme = await SchemeService(session).get_scheme(scheme_id)
    return SchemeResponse.model_validate(scheme)
