from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.api.schemas import AnalyticsOverviewResponse
from app.database.models import UserModel
from app.database.session import get_db_session
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
async def analytics_overview(
    days: int = Query(default=30, ge=1, le=365),
    _: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> AnalyticsOverviewResponse:
    stats = await AnalyticsService(session).get_overview(days=days)
    return AnalyticsOverviewResponse(**stats)
