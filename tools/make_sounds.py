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


BELL = ((1.0, 1.0), (2.0, 0.35), (2.76, 0.18), (5.4, 0.06))
# a real bell's 2.76 partial is a tritone above the note; the third harmonic is a clean fifth
CHIME = ((1.0, 1.0), (2.0, 0.35), (3.0, 0.14), (4.0, 0.06))


def bell(freq: float, dur: float, start: float, total: float, amp: float = 0.5, decay: float = 6.0, partials=BELL):
    """Bell-like note: fundamental + partials with exponential decay."""
    n_total = int(total * RATE)
    buf = [0.0] * n_total
    s0 = int(start * RATE)
    for i in range(int(dur * RATE)):
        j = s0 + i
        if j >= n_total:
            break
        t = i / RATE
        env = math.exp(-decay * t) * min(1.0, t / 0.004)  # 4 ms attack
        v = sum(a * math.sin(2 * math.pi * freq * m * t) for m, a in partials)
        buf[j] += amp * env * v
    return buf


def chime(freq: float, start: float, total: float, amp: float, decay: float):
    return bell(freq, total - start, start, total, amp, decay, CHIME)


def mix(*tracks, level: float = 0.85):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    peak = max(abs(v) for v in out) or 1.0
    return [v / peak * level for v in out]


def save(name: str, samples) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in samples))


# Every tier is in G and goes from the dominant (D) home to G, so each one sounds finished.
D4, G4, D5, G5, B5, D6, G6 = 293.66, 392.0, 587.33, 783.99, 987.77, 1174.66, 1567.98


def bronze() -> list[float]:
    """Short and dry, in a low register."""
    hit = BEATS[Tier.BRONZE].hit
    total = hit + 0.7
    return mix(chime(D4, 0.0, total, 0.3, 11.0), chime(G4, hit, total, 0.6, 8.0),
               chime(G5, hit, total, 0.25, 10.0), level=0.5)


def silver() -> list[float]:
    """Brighter, with one quiet echo."""
    hit = BEATS[Tier.SILVER].hit
    total = hit + 1.2
    return mix(chime(D5, 0.0, total, 0.3, 9.0), chime(G5, hit, total, 0.6, 5.5), chime(D6, hit, total, 0.3, 6.5),
               chime(G4, hit, total, 0.2, 6.0), chime(G5, hit + 0.24, total, 0.14, 6.0), level=0.68)


def gold() -> list[float]:
    """A call, a run that climbs while the card opens, and a full chord that rings."""
    beat = BEATS[Tier.GOLD]
    total = beat.hit + 2.2
    step = (beat.hit - beat.open) / 3
    run = [chime(f, beat.open + step * k, total, 0.1 + 0.03 * k, 9.0) for k, f in enumerate((G5, B5, D6))]
    chord = [chime(f, beat.hit, total, a, 2.6)
             for f, a in ((G4, 0.45), (D5, 0.3), (G5, 0.45), (B5, 0.3), (D6, 0.3), (G6, 0.25))]
    return mix(chime(D5, 0.0, total, 0.3, 5.0), chime(G4, 0.0, total, 0.2, 5.0), *run, *chord, level=0.9)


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
