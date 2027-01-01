import struct
import threading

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


def test_silent_when_off_or_for_bronze():
    calls = []
    r = Rumble(lambda: ["js0"], enabled=False, drive=lambda *a: calls.append(a))
    assert r.play(Tier.GOLD, "hit") == []
    r.enabled = True
    assert r.play(Tier.BRONZE, "hit") == []
    assert calls == []


def test_a_controller_that_fails_is_ignored():
    def broken(path, pattern):
        raise OSError("gone")

    for t in Rumble(lambda: ["js0"], drive=broken).play(Tier.GOLD, "hit"):
        t.join(2)
        assert not t.is_alive()


def test_finale_grows_and_its_blow_lands_on_the_burst():
    *rise, blow = PATTERNS[Tier.GOLD, "finale"]
    b = BEATS[Tier.GOLD]
    assert [f.strong for f in rise] == sorted(f.strong for f in rise)
    assert sum(f.ms for f in rise) == round((b.burst - b.close) * 1000)
    assert blow.strong == 1.0
