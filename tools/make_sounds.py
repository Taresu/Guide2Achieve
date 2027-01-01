"""Makes Guide2Achieve's sounds from original scores played by recorded instruments.

Every trophy has the same theme: two chords of expectation, then the home chord on the beat.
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
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from guide2achieve.core.reveal import BEATS, PLATINUM_FLASH, PLATINUM_LINES
from guide2achieve.core.tiers import Tier

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "sounds"
SOUNDFONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"

# General MIDI programs
TUBULAR_BELLS, HARP, TIMPANI, STRINGS, CHOIR, BRASS, HORN = 14, 46, 47, 48, 52, 61, 60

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



# E flat, F, G: the home chord arrives on the beat.
def bronze() -> list[Part]:
    b = BEATS[Tier.BRONZE]
    half = b.beat / 2
    return [
        Part(STRINGS, 96, 54, 75, chord(0, [51, 58, 63], 70, half) + chord(half, [53, 60, 65], 76, half)
             + chord(b.beat, [55, 62, 67], 96, 1.3), (0, b.beat, 50)),
        Part(HORN, 104, 80, 70, chord(b.beat, [55, 62], 100, 1.2)),
        Part(HARP, 100, 44, 80, chord(b.beat, [67, 71, 74], 88, 1.5, 0.02)),
    ]


def silver() -> list[Part]:
    b = BEATS[Tier.SILVER]
    half = b.beat / 2
    return [
        Part(STRINGS, 102, 50, 82, chord(0, [51, 58, 63, 67], 76, half) + chord(half, [53, 60, 65, 69], 84, half)
             + chord(b.beat, [55, 62, 67, 71, 74], 106, 1.7), (0, b.beat, 45)),
        Part(HORN, 108, 80, 78, chord(half, [65, 69], 80, half) + chord(b.beat, [55, 62, 67], 108, 1.5)),
        Part(HARP, 100, 40, 88, run(b.beat - 0.45, 0.055, [60, 65, 69, 72, 77, 81, 84], 66, 3) + chord(b.beat, [79, 83, 86], 86, 1.8, 0.025)),
        Part(TUBULAR_BELLS, 84, 88, 100, [(b.beat, 79, 84, 2.0)]),
    ]


def gold() -> list[Part]:
    b = BEATS[Tier.GOLD]
    half = b.beat / 2
    return [
        Part(STRINGS, 105, 50, 85, chord(0, [51, 58, 63, 67], 82, half) + chord(half, [53, 60, 65, 69], 92, half)
             + chord(b.beat, [55, 62, 67, 71, 74, 79], 115, 1.9), (0, b.beat, 45)),
        Part(HORN, 112, 80, 80, chord(0, [63, 67], 78, half) + chord(half, [65, 69], 90, half)
             + chord(b.beat, [55, 62, 67, 71], 116, 1.7)),
        Part(BRASS, 102, 64, 70, chord(b.beat, [67, 71, 74], 118, 1.2)),
        Part(HARP, 96, 40, 90, run(b.beat - 0.55, 0.06, [60, 65, 69, 72, 77, 81, 84, 89], 70, 3)
             + chord(b.beat, [79, 83, 86, 91], 84, 2.0, 0.03)),
        Part(TUBULAR_BELLS, 78, 90, 100, [(b.beat, 79, 88, 2.4), (b.beat, 67, 70, 2.4)]),
        Part(TIMPANI, 122, 64, 52, [(half, 41, 70, 0.4), (b.beat - 0.3, 41, 76, 0.2), (b.beat - 0.2, 41, 84, 0.2), (b.beat - 0.1, 41, 94, 0.2)]),
    ]


def platinum() -> list[Part]:
    """The same theme, longer and with a choir; then one soft note for each line of text."""
    hit, half = PLATINUM_FLASH, PLATINUM_FLASH / 2
    return [
        Part(STRINGS, 108, 50, 90, chord(0, [51, 58, 63, 67, 70], 84, half) + chord(half, [53, 60, 65, 69, 72], 96, half)
             + chord(hit, [43, 55, 62, 67, 71, 74, 79], 116, 3.4), (0, hit, 35)),
        Part(CHOIR, 110, 70, 100, chord(half, [60, 65, 69], 84, half) + chord(hit, [55, 62, 67, 71, 74], 108, 3.8)),
        Part(HORN, 112, 80, 85, chord(0, [63, 67], 76, half) + chord(half, [65, 69], 92, half)
             + chord(hit, [43, 55, 62, 67, 71], 116, 2.8)),
        Part(BRASS, 100, 64, 75, chord(hit, [67, 71, 74, 79], 116, 1.6)),
        Part(HARP, 104, 40, 95, run(0.35, 0.09, [60, 63, 67, 70, 75, 79, 82, 87], 54, 2)
             + run(hit - 0.55, 0.06, [60, 65, 69, 72, 77, 81, 84, 89], 74, 3) + chord(hit, [79, 83, 86, 91], 88, 2.4, 0.03)
             + [(at, n, 92, 1.6) for at, n in zip(PLATINUM_LINES, (86, 88, 91))]),
        Part(TUBULAR_BELLS, 84, 90, 105, [(hit, 79, 92, 3.0), (hit, 67, 76, 3.0)]
             + [(at, n, 62, 2.0) for at, n in zip(PLATINUM_LINES, (74, 76, 79))]),
        Part(TIMPANI, 118, 64, 55, [(half, 41, 72, 0.4), (hit - 0.3, 41, 76, 0.2), (hit - 0.2, 41, 84, 0.2), (hit - 0.1, 41, 94, 0.2)]),
    ]


def platinum_close() -> list[Part]:
    """A breath that resolves in two soft notes."""
    return [
        Part(STRINGS, 96, 54, 95, chord(0, [60, 65, 69], 70, 0.45) + chord(0.45, [55, 62, 67, 71], 76, 0.8), (0, 0.45, 50)),
        Part(HARP, 104, 44, 95, [(0.1, 84, 78, 1.0), (0.45, 79, 86, 1.2)]),
        Part(TUBULAR_BELLS, 74, 84, 105, [(0.45, 67, 60, 1.2)]),
    ]


@dataclass(frozen=True)
class Sound:
    score: Callable[[], list[Part]]
    loudness: float  # of the orchestra, in LUFS
    edge: float      # level of the chime and the deep beat under the landing
    beat: float      # when it lands
    ring: float      # how long it rings after that


SOUNDS = {
    "bronze": Sound(bronze, -23.5, 0.42, BEATS[Tier.BRONZE].beat, 2.2),
    "silver": Sound(silver, -21.0, 0.68, BEATS[Tier.SILVER].beat, 2.8),
    "gold": Sound(gold, -18.5, 1.0, BEATS[Tier.GOLD].beat, 3.6),
    "platinum": Sound(platinum, -17.5, 1.0, PLATINUM_FLASH, 5.4),
    "platinum_close": Sound(platinum_close, -23.0, 0.0, 0.45, 1.3),
}


def _varlen(n: int) -> bytes:
    out = [n & 127]
    while n := n >> 7:
        out.append(n & 127 | 128)
    return bytes(reversed(out))


def midi(parts: list[Part]) -> bytes:
    """A one-track MIDI file in which a tick is a millisecond."""
    events: list[tuple[int, int, bytes]] = []
    for i, part in enumerate(parts):
        ch = i if i < 9 else i + 1  # channel 10 is for drum kits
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


def render(name: str) -> None:
    sound = SOUNDS[name]
    total = sound.beat + sound.ring
    with tempfile.TemporaryDirectory() as tmp:
        mid, raw, chime_wav = Path(tmp, "score.mid"), Path(tmp, "raw.wav"), Path(tmp, "chime.wav")
        mid.write_bytes(midi(sound.score()))
        subprocess.run(["fluidsynth", "-ni", "-g", "0.5", "-r", str(RATE), "-o", "synth.reverb.room-size=0.75",
                        "-o", "synth.reverb.level=0.7", "-o", "synth.reverb.width=60", "-F", str(raw), SOUNDFONT, str(mid)],
                       check=True, capture_output=True)
        ring = [chime(f, 0.0, 2.2, a, 2.6) for f, a in
                ((392.0, 0.45), (587.33, 0.3), (783.99, 0.45), (987.77, 0.3), (1174.66, 0.3), (1567.98, 0.25))]
        save(chime_wav, mix(*ring, boom(98.0, 2.2, 0.9, 6.0), level=0.95 * sound.edge))
        report = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", "ebur128", "-f", "null", "-"],
                                check=True, capture_output=True, text=True).stderr
        gain = sound.loudness - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", report)[-1])
        ms = round(sound.beat * 1000)
        graph = (f"[1:a]aformat=channel_layouts=stereo,adelay={ms}|{ms},apad=whole_dur={total}[ring];"
                 f"[0:a]volume={gain}dB,apad=whole_dur={total}[band];"
                 "[band][ring]amix=inputs=2:normalize=0:duration=first,"
                 "alimiter=limit=0.89:attack=2:release=80:level=false,"
                 f"afade=t=out:st={total - 1}:d=1")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-i", str(chime_wav), "-t", str(total),
                        "-filter_complex", graph, "-ar", str(RATE), "-c:a", "pcm_s16le", "-bitexact",
                        str(OUT / f"{name}.wav")], check=True)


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
    for name in SOUNDS:
        render(name)


if __name__ == "__main__":
    main()
