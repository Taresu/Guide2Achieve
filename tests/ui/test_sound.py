import math
import struct
import wave

import pytest
from PySide6.QtCore import QVariantAnimation

from guide2achieve.core.reveal import BEATS, PLATINUM_FLASH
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
    hit = BEATS[tier].beat
    assert rms(tier.value, hit, hit + 0.05) > 2 * rms(tier.value, hit - 0.05, hit)


def test_higher_tiers_ring_longer():
    assert seconds("bronze") < seconds("silver") < seconds("gold")


def test_wavs_exist_and_valid():
    for k in ("bronze", "silver", "gold", "platinum", "platinum_close"):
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
    hits = [rms(t.value, BEATS[t].beat, BEATS[t].beat + 0.3) for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)]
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
    beats = [deep(t.value, BEATS[t].beat, BEATS[t].beat + 0.3) for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)]
    assert beats[0] * 1.3 < beats[1] and beats[1] * 1.3 < beats[2]
    assert beats[2] > 1800  # felt, not only heard


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
def test_the_beat_is_soft_and_leaves_soon(tier):
    hit = BEATS[tier].beat
    assert deep(tier.value, hit, hit + 0.1) < 0.5 * rms(tier.value, hit, hit + 0.1)  # under the music, not over it
    assert deep(tier.value, hit + 0.3, hit + 0.4) < 0.33 * deep(tier.value, hit, hit + 0.1)


def test_platinum_lands_on_its_beat_and_rings_on():
    assert rms("platinum", PLATINUM_FLASH, PLATINUM_FLASH + 0.05) > 1.5 * rms("platinum", PLATINUM_FLASH - 0.05, PLATINUM_FLASH)
    assert seconds("gold") < seconds("platinum") < 8
    assert 0.8 < seconds("platinum_close") < 2


def test_fading_out_leaves_the_volume_ready_for_the_next_one(qtbot, monkeypatch):
    sp = SoundPlayer(assets_dir() / "sounds", volume=0.6)
    eff, stopped = sp._effects["platinum"], []
    monkeypatch.setattr(eff, "stop", lambda: stopped.append(round(eff.volume(), 2)))
    sp.fade_out("platinum", ms=60)
    qtbot.waitUntil(lambda: bool(stopped), timeout=1000)
    assert stopped == [0.0] and eff.volume() == pytest.approx(0.6)


def test_fading_never_deletes_an_animation_in_use(qtbot):
    """Deleting one as it ended crashed Qt now and then: a single one lives as long as the player."""
    sp = SoundPlayer(assets_dir() / "sounds", volume=0.6)
    fade = sp._fade
    for _ in range(3):
        sp.fade_out("platinum", ms=10)
        qtbot.wait(40)
    assert sp._fade is fade and sp.findChildren(QVariantAnimation) == [fade]


def test_playing_again_during_the_fade_brings_the_volume_back(qtbot):
    sp = SoundPlayer(assets_dir() / "sounds", volume=0.6)
    sp.fade_out("platinum", ms=500)
    qtbot.wait(60)
    assert sp._effects["platinum"].volume() < 0.6
    sp.play("platinum")
    assert sp._effects["platinum"].volume() == pytest.approx(0.6)
    qtbot.wait(60)
    assert sp._effects["platinum"].volume() == pytest.approx(0.6)
