"""Gera os sons originais do Guide2Achieve (somente stdlib).

Uso: uv run python tools/make_sounds.py
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "sounds"


def bell(freq: float, dur: float, start: float, total: float, amp: float = 0.5, decay: float = 6.0):
    """Nota tipo sino: fundamental + parciais inarmônicas com decaimento exponencial."""
    n_total = int(total * RATE)
    buf = [0.0] * n_total
    s0 = int(start * RATE)
    partials = ((1.0, 1.0), (2.0, 0.35), (2.76, 0.18), (5.4, 0.06))
    for i in range(int(dur * RATE)):
        j = s0 + i
        if j >= n_total:
            break
        t = i / RATE
        env = math.exp(-decay * t) * min(1.0, t / 0.004)  # ataque de 4 ms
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


def main() -> None:
    total = 0.9
    trophy = mix(bell(1318.5, 0.9, 0.0, total, 0.5, 7.0), bell(1760.0, 0.8, 0.11, total, 0.6, 6.0))
    save("trophy.wav", trophy)

    total = 2.2
    notes = (783.99, 987.77, 1174.66, 1567.98)  # Sol-Si-Ré-Sol ascendente
    arp = [bell(f, 1.6, 0.09 * k, total, 0.45, 5.0) for k, f in enumerate(notes)]
    chord = [bell(f, 1.9, 0.45, total, 0.35, 2.2) for f in (783.99, 1174.66, 1567.98, 1975.53)]
    save("platinum.wav", mix(*arp, *chord))


if __name__ == "__main__":
    main()
