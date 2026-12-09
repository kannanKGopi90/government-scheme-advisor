"""Async PDF ingestion worker entrypoint (Sprint 2 implementation)."""
import asyncio
import logging

logger = logging.getLogger(__name__)


async def main() -> None:
    logger.info("Ingestion worker initialized and awaiting Sprint 2 queue tasks.")
    while True:
        await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
