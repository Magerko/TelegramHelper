import asyncio

import pytest

from src.core.supervisor import supervise


async def test_crashing_task_is_restarted_after_a_pause():
    runs = []

    async def flaky():
        runs.append(asyncio.get_running_loop().time())
        if len(runs) < 3:
            raise RuntimeError("boom")
        await asyncio.sleep(3600)

    task = asyncio.create_task(supervise("t", flaky, min_delay=0.05, max_delay=0.2))
    await asyncio.sleep(1.0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert len(runs) == 3
    assert runs[1] - runs[0] >= 0.04  # paused, not a busy loop
    assert runs[2] - runs[1] >= 0.08  # and the pause grows


async def test_task_that_returns_is_restarted_too():
    runs = []

    async def quits():
        runs.append(1)

    task = asyncio.create_task(supervise("t", quits, min_delay=0.02, max_delay=0.02))
    await asyncio.sleep(0.2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert len(runs) >= 3
