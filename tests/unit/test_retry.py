"""Unit tests for bounded async retry and timeout utilities."""

import asyncio

import pytest

from opsgraph.tools.retry import ToolExecutionError, run_with_retry


async def test_run_with_retry_recovers_on_second_attempt() -> None:
    calls = 0

    async def flaky() -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("Transient error")
        return "ok"

    result, attempts = await run_with_retry(
        flaky, max_attempts=3, timeout_seconds=2.0, base_delay_seconds=0.01
    )
    assert result == "ok"
    assert attempts == 2


async def test_run_with_retry_exhausts_attempts_on_timeout() -> None:
    async def slow() -> str:
        await asyncio.sleep(0.5)
        return "never"

    with pytest.raises(ToolExecutionError) as exc_info:
        await run_with_retry(
            slow, max_attempts=2, timeout_seconds=0.05, base_delay_seconds=0.01
        )
    assert exc_info.value.attempts == 2