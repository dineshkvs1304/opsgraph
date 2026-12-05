"""Bounded async retry and timeout utilities for tool execution."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


class ToolExecutionError(RuntimeError):
    """Raised when a tool fails after exhausting bounded retries."""

    def __init__(self, message: str, attempts: int) -> None:
        super().__init__(message)
        self.attempts = attempts


async def run_with_retry(
    func: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    timeout_seconds: float = 10.0,
    base_delay_seconds: float = 0.1,
) -> tuple[T, int]:
    """Execute an async callable with timeout and bounded exponential backoff.

    Returns a tuple of (result, attempts_used).
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = await asyncio.wait_for(func(), timeout=timeout_seconds)
            return result, attempt
        except Exception as exc:
            last_error = exc
            if attempt < max_attempts:
                await asyncio.sleep(base_delay_seconds * (2 ** (attempt - 1)))

    raise ToolExecutionError(
        f"Operation failed after {max_attempts} attempt(s): {last_error}",
        attempts=max_attempts,
    ) from last_error