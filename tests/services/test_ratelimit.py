import pytest

from guide2achieve.services.ratelimit import RateLimiter, call_with_retry
from guide2achieve.services.steam_api import SteamApiError


def test_rate_limiter_spaces_calls():
    t = {"now": 0.0}
    slept = []

    def sleep(s):
        slept.append(s)
        t["now"] += s

    rl = RateLimiter(4, clock=lambda: t["now"], sleep=sleep)
    for _ in range(3):
        rl.wait()
    assert slept == [0.25, 0.25]


def test_rate_limiter_no_wait_when_time_passed():
    t = {"now": 0.0}
    slept = []
    rl = RateLimiter(4, clock=lambda: t["now"], sleep=slept.append)
    rl.wait()
    t["now"] = 1.0
    rl.wait()
    assert slept == []


def test_retry_then_success():
    calls, sleeps = [], []

    def fn():
        calls.append(1)
        if len(calls) < 3:
            raise SteamApiError("server", 502)
        return "ok"

    assert call_with_retry(fn, sleep=sleeps.append) == "ok" and sleeps == [1, 2]


def test_non_retryable_raises_immediately():
    sleeps = []

    def fn():
        raise SteamApiError("profile_private", 403)

    with pytest.raises(SteamApiError):
        call_with_retry(fn, sleep=sleeps.append)
    assert sleeps == []


def test_gives_up_after_tries():
    sleeps = []

    def fn():
        raise SteamApiError("rate_limited", 429)

    with pytest.raises(SteamApiError) as e:
        call_with_retry(fn, sleep=sleeps.append)
    assert e.value.kind == "rate_limited" and sleeps == [1, 2]
