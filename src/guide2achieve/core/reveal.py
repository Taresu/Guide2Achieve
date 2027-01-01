"""When each part of a trophy notification appears: seconds in, 0..1 amounts out.

The widgets paint these states and tools/make_sounds.py places its notes on the same beats.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from guide2achieve.core.tiers import Tier

TROPHY_IN = 0.25    # the trophy fades in, together with the first hit
TEXT_IN = 0.25
TEXT_OUT = 0.15
SHUT = 0.35         # the box closes
TROPHY_OUT = 0.2    # the trophy fades away after its last shine
IMPACT = 0.45       # the jolt of light on the beat
GROW = 0.12         # the trophy's explosion in size
FORCE = {Tier.BRONZE: 0.5, Tier.SILVER: 0.75, Tier.GOLD: 1.0}  # a rarer trophy lands harder
BREATH = 1.8        # seconds per breath of the glow


@dataclass(frozen=True)
class Beats:
    open: float   # the box starts to open
    hit: float    # the box is open
    close: float  # the box starts to close
    end: float
    burst: float | None = None  # the trophy explodes in size, before the box opens

    @property
    def beat(self) -> float:
        """Where the sound lands, with the jolt, the side light and the controller."""
        return self.hit if self.burst is None else self.burst


BEATS = {
    Tier.BRONZE: Beats(1.1, 1.4, 11.4, 13.2),
    Tier.SILVER: Beats(1.3, 1.6, 11.6, 13.5),
    Tier.GOLD: Beats(2.2, 2.5, 12.5, 14.5, burst=1.3),
}


SIZE = {Tier.GOLD: 1.8}   # how big the trophy arrives, next to its size on the card
TURN = {Tier.GOLD: 450}   # degrees it turns until it faces the player


@dataclass(frozen=True)
class Arrival:
    scale: float
    turn: float  # degrees around its vertical axis


@dataclass(frozen=True)
class ToastState:
    entrance: float  # progress of the tier's own entrance
    trophy: float    # opacity
    icon: float      # opacity of the achievement's icon, which takes the trophy's place
    box: float       # how open the box is
    text: float
    glow: float
    impact: float  # strongest on the beat, then fades


def ramp(t: float, start: float, end: float) -> float:
    """Linear 0..1 between two moments."""
    if t >= end:
        return 1.0
    return 0.0 if t <= start else (t - start) / (end - start)


def ease_out(x: float) -> float:
    return 1 - (1 - x) ** 3


def ease_in(x: float) -> float:
    return x ** 3


def toast_state(tier: Tier, t: float) -> ToastState:
    b = BEATS[tier]
    shut = b.close + SHUT
    visible = ramp(t, 0, TROPHY_IN) * (1 - ramp(t, b.end - TROPHY_OUT, b.end))
    icon = ramp(t, b.open, b.hit) * (1 - ramp(t, b.close, shut))
    box = ease_out(ramp(t, b.open, b.hit)) * (1 - ease_in(ramp(t, b.close, shut)))
    text = ramp(t, b.hit, b.hit + TEXT_IN) * (1 - ramp(t, b.close, b.close + TEXT_OUT))
    shine = math.sin(math.pi * ramp(t, shut, b.end))
    breath = 0.7 + 0.2 * math.sin(2 * math.pi * t / BREATH)
    glow = min(1.0, breath + 0.3 * shine) * visible
    impact = FORCE[tier] * (1 - ramp(t, b.beat, b.beat + IMPACT)) ** 2 if t >= b.beat else 0.0
    return ToastState(ramp(t, 0, b.open), visible * (1 - icon), icon, box, text, glow, impact)


def arrival(tier: Tier, t: float) -> Arrival:
    """The trophy turns small, gathers itself, explodes in size on the beat and lands at its size on the card."""
    b = BEATS[tier]
    if b.burst is None:
        return Arrival(1.0, 0.0)
    big = SIZE[tier]
    small = 0.75 - 0.15 * ease_in(ramp(t, b.burst - 0.3, b.burst))
    scale = small + (big - small) * ease_out(ramp(t, b.burst, b.burst + GROW))
    scale += (1 - big) * ease_in(ramp(t, b.open - 0.3, b.open))
    return Arrival(scale, TURN[tier] * (1 - ease_out(ramp(t, 0, b.burst))))


def edge_light(tier: Tier, t: float) -> float:
    """Light on the edge of the screen: swells into the impact and dies away."""
    if tier is not Tier.GOLD:
        return 0.0
    hit = BEATS[tier].beat
    return ramp(t, hit - 0.05, hit) * (1 - ramp(t, hit, hit + 0.75)) ** 1.6


PLATINUM_FLASH = 1.8              # the trophy explodes in size, with the chord
PLATINUM_LINES = (2.5, 3.3, 4.1)  # title, game and count, one note each
PLATINUM_CALM = 5.0               # from here on it waits for the player
PLATINUM_CLOSE = 1.0              # how long the farewell takes
PLATINUM_PULSE = 4.0              # seconds between two pulses while it waits


@dataclass(frozen=True)
class PlatinumState:
    shards: float  # how far the crystals have come: 0 far away, 1 gathered
    trophy: float  # opacity
    scale: float
    flash: float
    sparks: float  # progress
    rays: float
    pulse: float
    lines: tuple[float, float, float]
    hint: float


def platinum_state(t: float) -> PlatinumState:
    """Crystals gather into a small trophy, which explodes in size on the chord; then the words, then the wait."""
    flash = PLATINUM_FLASH
    small = 0.34 + 0.1 * ramp(t, 0.9, flash - 0.3) - 0.08 * ease_in(ramp(t, flash - 0.3, flash))
    scale = small + (1.14 - small) * ease_out(ramp(t, flash, flash + GROW)) - 0.14 * ease_out(ramp(t, flash + GROW, flash + 0.7))
    since = (t - PLATINUM_CALM) % PLATINUM_PULSE if t >= PLATINUM_CALM else PLATINUM_PULSE
    return PlatinumState(
        shards=ramp(t, 0, flash),
        trophy=ramp(t, 0.9, flash),
        scale=scale,
        flash=ramp(t, flash - 0.04, flash) * (1 - ramp(t, flash, flash + 0.9)) ** 1.6,
        sparks=ramp(t, flash, flash + 1.3),
        rays=ramp(t, flash, flash + 0.5),
        pulse=math.sin(math.pi * ramp(since, 0, 0.9)) ** 2 if since < 0.9 else 0.0,
        lines=tuple(ramp(t, at, at + 0.5) for at in PLATINUM_LINES),
        hint=ramp(t, PLATINUM_CALM, PLATINUM_CALM + 0.6),
    )


PLATINUM_JOURNEY = 7.0  # the words have been read: the story of the game begins
PLATINUM_TOLD = 10.6    # and is complete


@dataclass(frozen=True)
class JourneyState:
    move: float  # the trophy makes room at the top
    stats: tuple[float, float, float]
    rarest: tuple[float, float, float]
    ends: float  # first and last achievement


def journey_state(t: float) -> JourneyState:
    x = ramp(t, PLATINUM_JOURNEY, PLATINUM_JOURNEY + 0.8)
    return JourneyState(
        move=x * x * (3 - 2 * x),
        stats=tuple(ease_out(ramp(t, at, at + 1.0)) for at in (7.6, 7.9, 8.2)),
        rarest=tuple(ease_out(ramp(t, at, at + 0.6)) for at in (8.9, 9.25, 9.6)),
        ends=ramp(t, 10.0, PLATINUM_TOLD),
    )
