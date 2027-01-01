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


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER))
def test_second_hit_lands_on_the_open_box(tier):
    hit = BEATS[tier].hit
    assert rms(tier.value, hit, hit + 0.05) > 2 * rms(tier.value, hit - 0.05, hit)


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


def test_gold_bursts_with_the_card():
    at = BEATS[Tier.GOLD].burst
    assert rms("gold", at, at + 0.1) > 2 * rms("gold", at - 0.1, at)
    assert rms("gold", at, at + 0.3) > rms("gold", BEATS[Tier.GOLD].hit, BEATS[Tier.GOLD].hit + 0.3)


def test_higher_tiers_hit_harder():
    at = {t: BEATS[t].burst or BEATS[t].hit for t in BEATS}
    hits = [rms(t.value, at[t], at[t] + 0.3) for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)]
    assert hits[0] < hits[1] < hits[2]


def test_gold_is_stereo_and_wide():
    with wave.open(str(assets_dir() / "sounds" / "gold.wav")) as w:
        assert w.getnchannels() == 2
        data = struct.unpack(f"<{w.getnframes() * 2}h", w.readframes(w.getnframes()))
    assert data[0::2] != data[1::2]
