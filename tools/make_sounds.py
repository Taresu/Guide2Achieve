"""Makes Guide2Achieve's sounds from original scores played by recorded instruments.

Every trophy has the same theme: two chords of expectation, then the home chord when the card opens.
The notes sit on the beats of core/reveal.py.
Needs fluidsynth, ffmpeg and the FluidR3 soundfont (`apt install fluidsynth fluid-soundfont-gm ffmpeg`).
Usage: uv run python tools/make_sounds.py
"""

from __future__ import annotations

import math
import re
import struct
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "sounds"
SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"

# General MIDI programs
TUBULAR_BELLS, HARP, TIMPANI, STRINGS, BRASS, HORN = 14, 46, 47, 48, 61, 60
DRUMS = -1
KICK, CRASH = 36, 49

Note = tuple[float, int, int, float]  # start, pitch, velocity, length


@dataclass(frozen=True)
class Part:
    program: int
    volume: int
    pan: int       # 0 left, 64 center, 127 right
    reverb: int
    notes: list[Note]
    swell: tuple[float, float, int] | None = None  # from, to, starting expression


def chord(at: float, pitches: list[int], velocity: int, length: float, roll: float = 0.0) -> list[Note]:
    return [(at + i * roll, n, velocity, length) for i, n in enumerate(pitches)]


def run(at: float, step: float, pitches: list[int], velocity: int, grow: int) -> list[Note]:
    return [(at + i * step, n, velocity + grow * i, 0.5) for i, n in enumerate(pitches)]



# E flat, F, G: the home chord arrives with the card.
def bronze() -> list[Part]:
    b = BEATS[Tier.BRONZE]
    half = b.hit / 2
    return [
        Part(STRINGS, 96, 54, 75, chord(0, [51, 58, 63], 70, half) + chord(half, [53, 60, 65], 76, half)
             + chord(b.hit, [55, 62, 67], 96, 1.3), (0, b.hit, 50)),
        Part(HORN, 104, 80, 70, chord(b.hit, [55, 62], 100, 1.2)),
        Part(HARP, 100, 44, 80, chord(b.hit, [67, 71, 74], 88, 1.5, 0.02)),
        Part(TIMPANI, 112, 64, 45, [(b.hit, 43, 100, 1.2)]),
    ]


def silver() -> list[Part]:
    b = BEATS[Tier.SILVER]
    half = b.hit / 2
    return [
        Part(STRINGS, 102, 50, 82, chord(0, [51, 58, 63, 67], 76, half) + chord(half, [53, 60, 65, 69], 84, half)
             + chord(b.hit, [55, 62, 67, 71, 74], 106, 1.7), (0, b.hit, 45)),
        Part(HORN, 108, 80, 78, chord(half, [65, 69], 80, half) + chord(b.hit, [55, 62, 67], 108, 1.5)),
        Part(HARP, 100, 40, 88, run(b.hit - 0.45, 0.055, [60, 65, 69, 72, 77, 81, 84], 66, 3) + chord(b.hit, [79, 83, 86], 86, 1.8, 0.025)),
        Part(TUBULAR_BELLS, 84, 88, 100, [(b.hit, 79, 84, 2.0)]),
        Part(TIMPANI, 118, 64, 50, [(b.hit, 43, 112, 1.5)]),
        Part(DRUMS, 84, 64, 75, [(b.hit, KICK, 100, 0.5)]),
    ]


def gold() -> list[Part]:
    b = BEATS[Tier.GOLD]
    half = b.hit / 2
    return [
        Part(STRINGS, 105, 50, 85, chord(0, [51, 58, 63, 67], 82, half) + chord(half, [53, 60, 65, 69], 92, half)
             + chord(b.hit, [55, 62, 67, 71, 74, 79], 115, 1.9), (0, b.hit, 45)),
        Part(HORN, 112, 80, 80, chord(0, [63, 67], 78, half) + chord(half, [65, 69], 90, half)
             + chord(b.hit, [55, 62, 67, 71], 116, 1.7)),
        Part(BRASS, 102, 64, 70, chord(b.hit, [67, 71, 74], 118, 1.2)),
        Part(HARP, 96, 40, 90, run(b.hit - 0.55, 0.06, [60, 65, 69, 72, 77, 81, 84, 89], 70, 3)
             + chord(b.hit, [79, 83, 86, 91], 84, 2.0, 0.03)),
        Part(TUBULAR_BELLS, 78, 90, 100, [(b.hit, 79, 88, 2.4), (b.hit, 67, 70, 2.4)]),
        Part(TIMPANI, 122, 64, 52, [(half, 41, 70, 0.4), (b.hit - 0.3, 41, 76, 0.2), (b.hit - 0.2, 41, 84, 0.2), (b.hit - 0.1, 41, 94, 0.2),
                                    (b.hit, 43, 120, 1.8)]),
        Part(DRUMS, 92, 64, 85, [(b.hit, CRASH, 80, 2.0), (b.hit, KICK, 100, 0.5)]),
    ]


# score, loudness of the orchestra (LUFS), level of the chime and the deep beat under the landing
TROPHIES = {Tier.BRONZE: (bronze, -23.5, 0.42), Tier.SILVER: (silver, -21.0, 0.68), Tier.GOLD: (gold, -18.5, 1.0)}
LENGTH = {Tier.BRONZE: 2.2, Tier.SILVER: 2.8, Tier.GOLD: 3.6}  # seconds after the card opens


def _varlen(n: int) -> bytes:
    out = [n & 127]
    while n := n >> 7:
        out.append(n & 127 | 128)
    return bytes(reversed(out))


def midi(parts: list[Part]) -> bytes:
    """A one-track MIDI file in which a tick is a millisecond."""
    events: list[tuple[int, int, bytes]] = []
    for i, part in enumerate(parts):
        ch = 9 if part.program == DRUMS else i if i < 9 else i + 1
        if part.program != DRUMS:
            events.append((0, 0, bytes([0xC0 | ch, part.program])))
        events += [(0, 1, bytes([0xB0 | ch, cc, v]))
                   for cc, v in ((7, part.volume), (10, part.pan), (91, part.reverb), (11, 127))]
        if part.swell:
            start, end, low = part.swell
            events += [(round((start + (end - start) * k / 20) * 1000), 1,
                        bytes([0xB0 | ch, 11, round(low + (127 - low) * (k / 20) ** 2)])) for k in range(21)]
        for at, pitch, velocity, length in part.notes:
            events.append((round(at * 1000), 3, bytes([0x90 | ch, pitch, velocity])))
            events.append((round((at + length) * 1000), 2, bytes([0x80 | ch, pitch, 0])))
    track, last = b"\0\xff\x51\x03" + (500000).to_bytes(3, "big"), 0
    for at, _order, message in sorted(events, key=lambda e: e[:2]):
        track += _varlen(at - last) + message
        last = at
    track += _varlen(2000) + b"\xff\x2f\0"
    return b"MThd" + struct.pack(">IHHH", 6, 0, 1, 500) + b"MTrk" + struct.pack(">I", len(track)) + track


def render(tier: Tier) -> None:
    score, loudness, edge = TROPHIES[tier]
    hit = BEATS[tier].hit
    total = hit + LENGTH[tier]
    with tempfile.TemporaryDirectory() as tmp:
        mid, raw, chime_wav = Path(tmp, "score.mid"), Path(tmp, "raw.wav"), Path(tmp, "chime.wav")
        mid.write_bytes(midi(score()))
        subprocess.run(["fluidsynth", "-ni", "-g", "0.5", "-r", str(RATE), "-o", "synth.reverb.room-size=0.75",
                        "-o", "synth.reverb.level=0.7", "-o", "synth.reverb.width=60", "-F", str(raw), SOUNDFONT, str(mid)],
                       check=True, capture_output=True)
        ring = [chime(f, 0.0, 2.2, a, 2.6) for f, a in
                ((392.0, 0.45), (587.33, 0.3), (783.99, 0.45), (987.77, 0.3), (1174.66, 0.3), (1567.98, 0.25))]
        save(chime_wav, mix(*ring, boom(98.0, 2.2, 1.3, 4.5), level=0.95 * edge))
        report = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "ebur128", "-f", "null", "-"],
                                check=True, capture_output=True, text=True).stderr
        gain = loudness - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", report)[-1])
        ms = round(hit * 1000)
        graph = (f"[1:a]aformat=channel_layouts=stereo,adelay={ms}|{ms},apad=whole_dur={total}[ring];"
                 f"[0:a]volume={gain}dB,apad=whole_dur={total}[band];"
                 "[band][ring]amix=inputs=2:normalize=0:duration=first,"
                 "alimiter=limit=0.89:attack=2:release=80:level=false,"
                 f"afade=t=out:st={total - 1}:d=1")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-i", str(chime_wav), "-t", str(total),
                        "-filter_complex", graph, "-ar", str(RATE), "-c:a", "pcm_s16le", "-bitexact",
                        str(OUT / f"{tier.value}.wav")], check=True)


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


def boom(freq: float, total: float, amp: float, decay: float) -> list[float]:
    """The beat you feel: a low body that falls slightly into its note."""
    buf, phase = [], 0.0
    for i in range(int(total * RATE)):
        t = i / RATE
        phase += 2 * math.pi * freq * (1 + 0.6 * math.exp(-28 * t)) / RATE
        buf.append(amp * math.exp(-decay * t) * min(1.0, t / 0.005) * math.sin(phase))
    return buf


def mix(*tracks, level: float = 0.85):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    peak = max(abs(v) for v in out) or 1.0
    return [v / peak * level for v in out]


def save(path: Path, samples: list[float]) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in samples))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for tier in TROPHIES:
        render(tier)

    total = 2.2
    notes = (783.99, 987.77, 1174.66, 1567.98)  # ascending G-B-D-G
    arp = [bell(f, 1.6, 0.09 * k, total, 0.45, 5.0) for k, f in enumerate(notes)]
    chord = [bell(f, 1.9, 0.45, total, 0.35, 2.2) for f in (783.99, 1174.66, 1567.98, 1975.53)]
    save(OUT / "platinum.wav", mix(*arp, *chord))



if __name__ == "__main__":
    main()
