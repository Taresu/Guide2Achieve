"""Generates Guide2Achieve's original sounds.

The notes sit on the beats of core/reveal.py, so sound and animation stay together.
Usage: uv run python tools/make_sounds.py
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "sounds"


def bell(freq: float, dur: float, start: float, total: float, amp: float = 0.5, decay: float = 6.0):
    """Bell-like note: fundamental + inharmonic partials with exponential decay."""
    n_total = int(total * RATE)
    buf = [0.0] * n_total
    s0 = int(start * RATE)
    partials = ((1.0, 1.0), (2.0, 0.35), (2.76, 0.18), (5.4, 0.06))
    for i in range(int(dur * RATE)):
        j = s0 + i
        if j >= n_total:
            break
        t = i / RATE
        env = math.exp(-decay * t) * min(1.0, t / 0.004)  # 4 ms attack
        v = sum(a * math.sin(2 * math.pi * freq * m * t) for m, a in partials)
        buf[j] += amp * env * v
    return buf


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    peak = max(abs(v) for v in out) or 1.0
    return [v / peak * 0.85 for v in out]


def save(name: str, samples) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in samples))


def bronze() -> list[float]:
    """Short and dry, in a low register."""
    hit = BEATS[Tier.BRONZE].hit
    total = hit + 0.7
    return mix(bell(523.25, 0.5, 0.0, total, 0.35, 11.0),
               bell(783.99, 0.7, hit, total, 0.6, 8.0))


def silver() -> list[float]:
    """Brighter, with one quiet echo."""
    hit = BEATS[Tier.SILVER].hit
    total = hit + 1.2
    return mix(bell(783.99, 0.6, 0.0, total, 0.35, 9.0),
               bell(1174.66, 1.0, hit, total, 0.6, 6.0), bell(1567.98, 1.0, hit, total, 0.2, 7.0),
               bell(1174.66, 0.9, hit + 0.22, total, 0.14, 7.0))


def gold() -> list[float]:
    """A quick rise, then a full chord that rings."""
    hit = BEATS[Tier.GOLD].hit
    total = hit + 2.2
    rise = [bell(f, 0.8, 0.07 * k, total, 0.28, 7.0) for k, f in enumerate((783.99, 987.77, 1174.66))]
    chord = [bell(f, 2.2, hit, total, a, 2.6)
             for f, a in ((392.0, 0.4), (783.99, 0.45), (1174.66, 0.4), (1567.98, 0.35), (1975.53, 0.2))]
    return mix(*rise, *chord)


def main() -> None:
    save("bronze.wav", bronze())
    save("silver.wav", silver())
    save("gold.wav", gold())

    total = 2.2
    notes = (783.99, 987.77, 1174.66, 1567.98)  # ascending G-B-D-G
    arp = [bell(f, 1.6, 0.09 * k, total, 0.45, 5.0) for k, f in enumerate(notes)]
    chord = [bell(f, 1.9, 0.45, total, 0.35, 2.2) for f in (783.99, 1174.66, 1567.98, 1975.53)]
    save("platinum.wav", mix(*arp, *chord))


if __name__ == "__main__":
    main()
