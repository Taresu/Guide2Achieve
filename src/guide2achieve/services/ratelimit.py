"""Limite de requisições por segundo e retry com backoff para a Steam Web API."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class RateLimiter:
    def __init__(self, per_second: float = 4.0, clock=time.monotonic, sleep=time.sleep) -> None:
        self._interval = 1.0 / per_second
        self._clock = clock
        self._sleep = sleep
        self._next = None
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = self._clock()
            if self._next is not None and now < self._next:
                self._sleep(self._next - now)
                now = self._next
            self._next = now + self._interval


def _retryable(e: Exception) -> bool:
    from guide2achieve.services.steam_api import SteamApiError

    return isinstance(e, SteamApiError) and e.kind in ("rate_limited", "server", "network")


def call_with_retry(fn: Callable[[], T], *, tries: int = 3, backoff: tuple[float, ...] = (1, 2, 4),
                    sleep=time.sleep, retry_on: Callable[[Exception], bool] = _retryable) -> T:
    for attempt in range(tries):
        try:
            return fn()
        except Exception as e:
            if not retry_on(e) or attempt == tries - 1:
                raise
            sleep(backoff[min(attempt, len(backoff) - 1)])
    raise AssertionError("inalcançável")
