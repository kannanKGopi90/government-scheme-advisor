from __future__ import annotations

import json
import logging
import logging.handlers
import queue
import sys
from datetime import UTC, datetime

_listener: logging.handlers.QueueListener | None = None


class JsonFormatter(logging.Formatter):
    """Structured JSON formatter capturing request and latency metrics."""

    _EXTRA_FIELDS = ("request_id", "method", "path", "status_code", "duration_ms")

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for field in self._EXTRA_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def setup_logging(level: str = "INFO") -> None:
    """Configure non-blocking QueueHandler + QueueListener structured JSON logging."""
    global _listener
    if _listener is not None:
        return

    log_queue: queue.Queue[logging.LogRecord] = queue.Queue(-1)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(JsonFormatter())

    _listener = logging.handlers.QueueListener(
        log_queue, stream_handler, respect_handler_level=True
    )
    _listener.start()

    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.addHandler(logging.handlers.QueueHandler(log_queue))


def stop_logging() -> None:
    global _listener
    if _listener is not None:
        _listener.stop()
        _listener = None
