"""Keeps background loops alive: a crash is logged and the loop is started again after a pause."""
import asyncio
import logging
import time
from collections.abc import Awaitable, Callable


logger = logging.getLogger(__name__)


async def supervise(
    name: str,
    factory: Callable[[], Awaitable[None]],
    *,
    min_delay: float = 5.0,
    max_delay: float = 300.0,
    healthy_after: float = 60.0,
) -> None:
    delay = min_delay
    while True:
        started = time.monotonic()
        try:
            await factory()
            logger.error("background task %s returned unexpectedly, restarting in %.0fs", name, delay)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("background task %s crashed, restarting in %.0fs", name, delay)
        if time.monotonic() - started >= healthy_after:
            delay = min_delay  # it ran fine for a while, so this is a fresh failure, not a crash loop
        await asyncio.sleep(delay)
        delay = min(delay * 2, max_delay)
