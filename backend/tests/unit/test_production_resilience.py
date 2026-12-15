import json
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.api.deps import rate_limit_auth
from app.core.circuit_breaker import CircuitBreaker, CircuitState, gemini_breaker
from app.core.logging import JsonFormatter
from app.rag.chain import stream_rag_answer
from app.rag.retriever import RetrievedChunk


def test_circuit_breaker_transitions() -> None:
    cb = CircuitBreaker("test", failure_threshold=2, recovery_timeout=0.0)
    assert cb.state == CircuitState.CLOSED
    assert cb.allow_request() is True

    cb.record_failure()
    assert cb.state == CircuitState.CLOSED
    cb.record_failure()
    assert cb.state == CircuitState.OPEN

    # recovery_timeout=0.0 allows transition to HALF_OPEN immediately
    assert cb.allow_request() is True
    assert cb.state == CircuitState.HALF_OPEN

    cb.record_success()
    assert cb.state == CircuitState.CLOSED


def test_json_formatter_outputs_structured_metrics() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="app.http",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="http_request",
        args=(),
        exc_info=None,
    )
    record.request_id = "req-123"
    record.method = "GET"
    record.path = "/api/v1/health"
    record.status_code = 200
    record.duration_ms = 4.2

    parsed = json.loads(formatter.format(record))
    assert parsed["msg"] == "http_request"
    assert parsed["request_id"] == "req-123"
    assert parsed["status_code"] == 200
    assert parsed["duration_ms"] == 4.2


@pytest.mark.asyncio
async def test_rate_limit_auth_atomic_pipeline_blocks_excess() -> None:
    req = MagicMock()
    req.client.host = "127.0.0.1"

    pipe_mock = MagicMock()
    pipe_mock.incr = MagicMock()
    pipe_mock.expire = MagicMock()
    pipe_mock.execute = AsyncMock(return_value=[11, True])
    pipe_cm = MagicMock()
    pipe_cm.__aenter__ = AsyncMock(return_value=pipe_mock)
    pipe_cm.__aexit__ = AsyncMock(return_value=None)

    redis_mock = MagicMock()
    redis_mock.pipeline = MagicMock(return_value=pipe_cm)
    redis_mock.aclose = AsyncMock()

    with patch("app.api.deps.get_redis_client", return_value=redis_mock):
        with pytest.raises(HTTPException) as exc:
            await rate_limit_auth(req)
        assert exc.value.status_code == 429


@pytest.mark.asyncio
async def test_stream_rag_answer_falls_back_to_secondary_model() -> None:
    gemini_breaker.record_success()

    async def failing_stream(_messages):
        raise RuntimeError("Primary model overloaded")
        yield  # pragma: no cover

    async def fallback_stream(_messages):
        yield SimpleNamespace(content="Fallback answer [1].")

    primary_mock = MagicMock()
    primary_mock.astream = failing_stream
    fallback_mock = MagicMock()
    fallback_mock.astream = fallback_stream

    chunk = RetrievedChunk(
        chunk_id="c1",
        document_id="d1",
        scheme_id="s1",
        scheme_title="PM-KISAN",
        page_number=1,
        section_title="Benefits",
        text="Rs 6000 per year.",
        score=0.9,
    )

    with (
        patch("app.rag.chain.get_settings") as mock_settings,
        patch(
            "app.rag.chain.ChatGoogleGenerativeAI.model_validate",
            side_effect=[primary_mock, fallback_mock],
        ),
    ):
        mock_settings.return_value = SimpleNamespace(
            GEMINI_CHAT_MODEL="gemini-2.5-pro",
            GEMINI_FALLBACK_CHAT_MODEL="gemini-2.5-flash",
            GEMINI_API_KEY="test-key",
        )
        tokens = [
            tok
            async for tok in stream_rag_answer(
                question="What is PM-KISAN?",
                chunks=[chunk],
                profile=None,
                history=[],
            )
        ]

    assert "".join(tokens) == "Fallback answer [1]."
