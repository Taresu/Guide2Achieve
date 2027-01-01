import struct
import threading

import pytest

from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.rumble import PATTERNS, Rumble, ff_rumble


def test_effect_matches_the_kernel_struct():
    data = ff_rumble(0.5, 1.0, 300)
    assert len(data) == 48  # struct ff_effect on 64-bit
    kind, effect_id, _dir, _btn, _gap, length, delay = struct.unpack_from("<HhHHHHH", data)
    assert (kind, effect_id, length, delay) == (0x50, -1, 300, 0)
    assert struct.unpack_from("<HH", data, 16) == (32767, 65535)


def test_plays_on_every_controller_when_enabled():
    done, calls = threading.Event(), []

    def drive(path, pattern):
        calls.append((path, pattern))
        if len(calls) == 2:
            done.set()

    r = Rumble(lambda: ["js0", "js1"], drive=drive)
    r.play(Tier.GOLD, "hit")
    assert done.wait(2)
    assert sorted(calls) == [("js0", PATTERNS[Tier.GOLD, "hit"]), ("js1", PATTERNS[Tier.GOLD, "hit"])]


def test_silent_when_off():
    calls = []
    r = Rumble(lambda: ["js0"], enabled=False, drive=lambda *a: calls.append(a))
    assert r.play(Tier.GOLD, "hit") == []
    assert calls == []


def test_a_controller_that_fails_is_ignored():
    def broken(path, pattern):
        raise OSError("gone")

    for t in Rumble(lambda: ["js0"], drive=broken).play(Tier.GOLD, "hit"):
        t.join(2)
        assert not t.is_alive()


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
def test_finale_grows_and_its_blow_lands_on_the_burst(tier):
    *rise, blow = PATTERNS[tier, "finale"]
    b = BEATS[tier]
    assert [f.strong for f in rise] == sorted(f.strong for f in rise)
    assert sum(f.ms for f in rise) == pytest.approx((b.burst - b.charge) * 1000, abs=8)
    assert blow.strong > rise[-1].strong


def test_higher_tiers_shake_harder():
    blows = [PATTERNS[t, "finale"][-1].strong for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)]
    assert blows[0] < blows[1] < blows[2] == 1.0
