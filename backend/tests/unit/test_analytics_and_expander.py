from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.api.deps import _enforce_rate_limit
from app.rag.query_expander import expand_query
from app.services.analytics_service import AnalyticsService
from app.services.chat_service import _sse_event


@pytest.mark.asyncio
async def test_analytics_service_delegates_to_repo() -> None:
    session = AsyncMock()
    svc = AnalyticsService(session)
    expected = {"days": 7, "total_chats": 5}
    svc.repo = MagicMock()
    svc.repo.get_overview_stats = AsyncMock(return_value=expected)

    result = await svc.get_overview(days=7)
    assert result == expected
    svc.repo.get_overview_stats.assert_awaited_once_with(days=7)


@pytest.mark.asyncio
async def test_query_expander_offline_adds_scheme_hints() -> None:
    with patch("app.rag.query_expander.get_settings") as mock_settings:
        mock_settings.return_value = MagicMock(GEMINI_API_KEY="")
        expanded = await expand_query("Am I eligible for pm-kisan?")
        assert "Pradhan Mantri Kisan Samman Nidhi" in expanded


def test_sse_event_formatting() -> None:
    frame = _sse_event("token", {"delta": "hello"})
    assert frame == 'event: token\ndata: {"delta": "hello"}\n\n'


@pytest.mark.asyncio
async def test_rate_limit_blocks_after_threshold() -> None:
    req = MagicMock()
    req.client.host = "127.0.0.1"

    pipe_mock = MagicMock()
    pipe_mock.incr = MagicMock()
    pipe_mock.expire = MagicMock()
    pipe_mock.execute = AsyncMock(return_value=[21, False])
    pipe_cm = MagicMock()
    pipe_cm.__aenter__ = AsyncMock(return_value=pipe_mock)
    pipe_cm.__aexit__ = AsyncMock(return_value=None)

    redis_mock = MagicMock()
    redis_mock.pipeline = MagicMock(return_value=pipe_cm)
    redis_mock.aclose = AsyncMock()

    with patch("app.api.deps.get_redis_client", return_value=redis_mock):
        with pytest.raises(HTTPException) as exc:
            await _enforce_rate_limit(req, bucket="chat", max_requests=20)
        assert exc.value.status_code == 429
