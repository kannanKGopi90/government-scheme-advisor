from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Date, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AnalyticsEventModel, ChatMessageModel, SchemeModel
from app.domain.enums import MessageRole


class AnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_overview_stats(self, days: int = 30) -> dict[str, Any]:
        since = datetime.now(UTC) - timedelta(days=days)

        # Daily chat user messages
        day_col = cast(ChatMessageModel.created_at, Date)
        daily_res = await self.session.execute(
            select(day_col, func.count())
            .where(
                ChatMessageModel.role == MessageRole.USER,
                ChatMessageModel.created_at >= since,
            )
            .group_by(day_col)
            .order_by(day_col.asc())
        )
        daily_chats = [
            {"date": str(day), "count": int(cnt)} for day, cnt in daily_res.all()
        ]

        # Average RAG/search latency
        avg_lat_res = await self.session.execute(
            select(func.avg(AnalyticsEventModel.latency_ms)).where(
                AnalyticsEventModel.latency_ms.is_not(None),
                AnalyticsEventModel.created_at >= since,
            )
        )
        avg_latency = avg_lat_res.scalar_one()

        # Total chat queries & eligibility checks
        event_counts_res = await self.session.execute(
            select(AnalyticsEventModel.event_type, func.count())
            .where(AnalyticsEventModel.created_at >= since)
            .group_by(AnalyticsEventModel.event_type)
        )
        event_counts = {etype: int(cnt) for etype, cnt in event_counts_res.all()}

        # Popular schemes
        pop_res = await self.session.execute(
            select(SchemeModel.id, SchemeModel.title, func.count(AnalyticsEventModel.id))
            .join(AnalyticsEventModel, AnalyticsEventModel.scheme_id == SchemeModel.id)
            .where(AnalyticsEventModel.created_at >= since)
            .group_by(SchemeModel.id, SchemeModel.title)
            .order_by(func.count(AnalyticsEventModel.id).desc())
            .limit(10)
        )
        popular_schemes = [
            {"scheme_id": str(sid), "title": title, "interactions": int(cnt)}
            for sid, title, cnt in pop_res.all()
        ]

        return {
            "days": days,
            "total_chats": event_counts.get("chat_query", 0),
            "total_eligibility_checks": event_counts.get("eligibility_check", 0),
            "avg_search_latency_ms": round(float(avg_latency), 1) if avg_latency else 0.0,
            "daily_chats": daily_chats,
            "popular_schemes": popular_schemes,
        }
