import math
import struct
import wave

import pytest

from guide2achieve.core.reveal import BEATS, ROLL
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


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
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


def test_higher_tiers_hit_harder():
    hits = [rms(t.value, BEATS[t].hit, BEATS[t].hit + 0.3) for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)]
    assert hits[0] < hits[1] < hits[2]


def test_gold_is_stereo_and_wide():
    with wave.open(str(assets_dir() / "sounds" / "gold.wav")) as w:
        assert w.getnchannels() == 2
        data = struct.unpack(f"<{w.getnframes() * 2}h", w.readframes(w.getnframes()))
    assert data[0::2] != data[1::2]


def deep(name, start, end):
    """Level below about 150 Hz."""
    data, rate = samples(name)
    low, k, out = 0.0, 1 - math.exp(-2 * math.pi * 150 / rate), []
    for v in data[:int(end * rate)]:
        low += k * (v - low)
        out.append(low)
    part = out[int(start * rate):]
    return math.sqrt(sum(v * v for v in part) / len(part))


def test_a_deep_beat_lands_with_the_card_and_grows_with_the_tier():
    beats = [deep(t.value, BEATS[t].hit, BEATS[t].hit + 0.3) for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)]
    assert beats[0] * 1.3 < beats[1] and beats[1] * 1.3 < beats[2]
    assert beats[2] > 2850  # felt, not only heard


def test_gold_ends_with_a_roll_that_grows_and_bursts_with_the_trophy():
    back = BEATS[Tier.GOLD].burst
    roll = [rms("gold", back - ROLL * (4 - i) / 4, back - ROLL * (3 - i) / 4) for i in range(4)]
    assert roll == sorted(roll) and roll[-1] > 2 * roll[0]
    assert roll[-1] > 0.5 * rms("gold", back, back + 0.3)  # heard over the game
    assert rms("gold", back, back + 0.1) > 1.5 * rms("gold", back - 0.1, back)


def test_the_snare_is_in_front_of_the_roll():
    """A snare lives above 2 kHz; strings and timpani alone leave little there."""
    back = BEATS[Tier.GOLD].burst
    data, rate = samples("gold")
    part = data[int((back - 0.4) * rate):int(back * rate)]
    low, k, high = 0.0, 1 - math.exp(-2 * math.pi * 2000 / rate), 0.0
    for v in part:
        low += k * (v - low)
        high += (v - low) ** 2
    assert high > 0.3 * sum(v * v for v in part)
