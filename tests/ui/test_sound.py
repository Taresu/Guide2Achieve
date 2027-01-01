import math
import struct
import wave

import pytest

from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.sound import SoundPlayer, assets_dir


def samples(name):
    with wave.open(str(assets_dir() / "sounds" / f"{name}.wav")) as w:
        n = w.getnchannels()
        data = struct.unpack(f"<{w.getnframes() * n}h", w.readframes(w.getnframes()))
        return [sum(data[i:i + n]) / n for i in range(0, len(data), n)], w.getframerate()


def rms(name, start, end):
    data, rate = samples(name)
    part = data[int(start * rate):int(end * rate)]
    return math.sqrt(sum(v * v for v in part) / len(part))


def seconds(name):
    data, rate = samples(name)
    return len(data) / rate


TIERS = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)


@pytest.mark.parametrize("tier", TIERS)
def test_sound_lands_with_the_card_and_bursts_with_it(tier):
    b, name = BEATS[tier], tier.value
    assert rms(name, b.hit, b.hit + 0.2) > rms(name, b.hit - 0.2, b.hit)
    assert rms(name, b.burst, b.burst + 0.1) > 2 * rms(name, b.burst - 0.1, b.burst)
    assert rms(name, b.burst, b.burst + 0.3) > 1.5 * rms(name, b.hit, b.hit + 0.3)


def test_higher_tiers_ring_longer():
    assert seconds("bronze") < seconds("silver") < seconds("gold")


def test_wavs_exist_and_valid():
    for k in ("bronze", "silver", "gold", "platinum"):
        with wave.open(str(assets_dir() / "sounds" / f"{k}.wav")) as w:
            assert w.getframerate() == 44100 and w.getnframes() > 0


def test_muted_does_not_play(qtbot, monkeypatch):
    sp = SoundPlayer(assets_dir() / "sounds", muted=True)
    played = []
    monkeypatch.setattr(sp, "_play_effect", lambda k: played.append(k))
    sp.play("gold")
    assert played == []
    sp.set_muted(False)
    sp.play("platinum")
    assert played == ["platinum"]


def test_volume_clamped(qtbot):
    sp = SoundPlayer(assets_dir() / "sounds")
    sp.set_volume(3)
    assert sp.volume == 1.0
    sp.set_volume(-1)
    assert sp.volume == 0.0


def test_higher_tiers_burst_louder():
    blows = [rms(t.value, BEATS[t].burst, BEATS[t].burst + 0.3) for t in TIERS]
    assert blows[0] * 1.15 < blows[1] and blows[1] * 1.15 < blows[2]


def test_gold_is_stereo_and_wide():
    with wave.open(str(assets_dir() / "sounds" / "gold.wav")) as w:
        assert w.getnchannels() == 2
        data = struct.unpack(f"<{w.getnframes() * 2}h", w.readframes(w.getnframes()))
    assert data[0::2] != data[1::2]
