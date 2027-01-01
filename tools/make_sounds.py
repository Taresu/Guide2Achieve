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
    """Mono from one list of samples, stereo from a (left, right) pair."""
    sides = samples if isinstance(samples, tuple) else (samples,)
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(len(sides))
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for frame in zip(*sides) for v in frame))


# Every tier is in G and goes from the dominant (D) home to G, so each one sounds finished.
G2, D4, G4, D5, G5, B5, D6, G6 = 98.0, 293.66, 392.0, 587.33, 783.99, 987.77, 1174.66, 1567.98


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


def pan(track: list[float], where: float) -> tuple[list[float], list[float]]:
    """Places a track between left (-1) and right (1)."""
    angle = (where + 1) * math.pi / 4
    left, right = math.cos(angle), math.sin(angle)
    return [v * left for v in track], [v * right for v in track]


def add(*tracks: list[float]) -> list[float]:
    return [sum(vs) for vs in zip(*tracks)]


def room(dry: list[float], wet: float, offset: int, feedback: float = 0.8) -> list[float]:
    """Schroeder reverb; a different `offset` on each side makes the room wide."""
    tail = [0.0] * len(dry)
    for delay in (1116, 1277, 1422, 1617):
        d, buf, low = delay + offset, [0.0] * (delay + offset), 0.0
        for i, v in enumerate(dry):
            out = buf[i % d]
            low = out * 0.65 + low * 0.35  # the highs die first, as in a real room
            buf[i % d] = v + low * feedback
            tail[i] += out / 4
    for delay in (556, 225):
        d, buf = delay + offset, [0.0] * (delay + offset)
        for i, v in enumerate(tail):
            out = buf[i % d]
            buf[i % d] = v + out * 0.5
            tail[i] = out - v * 0.5
    return [v + wet * t for v, t in zip(dry, tail)]


def boom(freq: float, start: float, total: float, amp: float, decay: float) -> list[float]:
    """A low body under the impact, which falls slightly into its note."""
    buf, s0, phase = [0.0] * int(total * RATE), int(start * RATE), 0.0
    for i in range(len(buf) - s0):
        t = i / RATE
        phase += 2 * math.pi * freq * (1 + 0.6 * math.exp(-28 * t)) / RATE
        buf[s0 + i] = amp * math.exp(-decay * t) * min(1.0, t / 0.005) * math.sin(phase)
    return buf


def swell(freq: float, start: float, end: float, total: float, amp: float) -> list[float]:
    """A note that grows out of nothing and lets go at `end`: expectation."""
    buf = [0.0] * int(total * RATE)
    for i in range(int(start * RATE), int(end * RATE)):
        t = i / RATE
        k = (t - start) / (end - start)
        release = min(1.0, (end - t) / 0.05)
        buf[i] = amp * k ** 2.5 * release * (math.sin(2 * math.pi * freq * t) + 0.5 * math.sin(2 * math.pi * freq * 1.004 * t))
    return buf


def stereo(sides: tuple[list[float], list[float]], level: float) -> tuple[list[float], list[float]]:
    """Fades the very end and brings both sides to the same peak."""
    peak = max(max(map(abs, side)) for side in sides) or 1.0
    n, fade = len(sides[0]), int(0.3 * RATE)
    return tuple([v / peak * level * min(1.0, (n - i) / fade) for i, v in enumerate(side)] for side in sides)


def gold() -> tuple[list[float], list[float]]:
    """A call, a run that climbs across the room while the card opens, and a full chord with a deep body."""
    beat = BEATS[Tier.GOLD]
    total = beat.hit + 3.0
    step = (beat.hit - beat.open) / 3
    parts = [(chime(D5, 0.0, total, 0.3, 5.0), -0.3), (chime(G4, 0.0, total, 0.22, 5.0), 0.2),
             (swell(G4, 0.15, beat.hit - 0.03, total, 0.07), -0.5), (swell(D5, 0.15, beat.hit - 0.03, total, 0.05), 0.5)]
    parts += [(chime(f, beat.open + step * k, total, 0.1 + 0.03 * k, 9.0), x)
              for k, (f, x) in enumerate(((G5, -0.7), (B5, 0.0), (D6, 0.7)))]
    parts += [(chime(f, beat.hit, total, a, 2.4), x) for f, a, x in (
        (G4, 0.42, 0.0), (D5, 0.3, -0.5), (G5, 0.45, 0.25), (B5, 0.3, -0.35), (D6, 0.3, 0.6), (G6, 0.22, -0.7))]
    parts.append((boom(G2, beat.hit, total, 0.75, 4.5), 0.0))
    panned = [pan(track, where) for track, where in parts]
    return stereo((room(add(*(p[0] for p in panned)), 0.5, 0), room(add(*(p[1] for p in panned)), 0.5, 23)), 0.92)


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
