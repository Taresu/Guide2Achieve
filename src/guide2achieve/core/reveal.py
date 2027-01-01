"""When each part of a trophy notification appears: seconds in, 0..1 amounts out.

The widgets paint these states and tools/make_sounds.py places its notes on the same beats.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from guide2achieve.core.tiers import Tier

TROPHY_IN = 0.25    # the trophy fades in, together with the first hit
TEXT_IN = 0.25
TROPHY_OUT = 0.2    # the trophy fades away after its last shine
IMPACT = 0.45       # the jolt of light on the second hit
FORCE = {Tier.BRONZE: 0.5, Tier.SILVER: 0.75, Tier.GOLD: 1.0}  # a rarer trophy lands harder
BLAST = 0.8         # the explosion of the card
POWER = {Tier.BRONZE: 0.4, Tier.SILVER: 0.7, Tier.GOLD: 1.0}  # of the explosion
BORDER = {Tier.BRONZE: 0.35, Tier.SILVER: 0.6, Tier.GOLD: 1.0}  # light around the screen
BLAZE = {Tier.BRONZE: 0.5, Tier.SILVER: 0.72, Tier.GOLD: 1.0}
BREATH = 1.8        # seconds per breath of the glow


@dataclass(frozen=True)
class Beats:
    open: float   # the box starts to open
    hit: float    # the box is open: second hit of the sound
    charge: float  # the card starts to fill with energy
    burst: float   # and explodes: the peak of the sound
    end: float


BEATS = {
    Tier.BRONZE: Beats(0.5, 0.8, 3.0, 3.5, 4.3),
    Tier.SILVER: Beats(0.6, 0.9, 3.5, 4.2, 5.1),
    Tier.GOLD: Beats(0.8, 1.1, 4.0, 5.0, 6.1),
}


SIZE = {Tier.BRONZE: 1.2, Tier.SILVER: 1.4, Tier.GOLD: 1.8}   # how big the trophy arrives, next to its size on the card
TURN = {Tier.BRONZE: 270, Tier.SILVER: 450, Tier.GOLD: 450}   # degrees it turns until it faces the player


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
    impact: float  # strongest on the second hit, then fades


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
    whole = t < b.burst  # until the very moment it bursts
    visible = ramp(t, 0, TROPHY_IN) * (1 - ramp(t, b.end - TROPHY_OUT, b.end))
    icon = ramp(t, b.open, b.hit) if whole else 0.0
    box = ease_out(ramp(t, b.open, b.hit)) if whole else 0.0
    text = ramp(t, b.hit, b.hit + TEXT_IN) if whole else 0.0
    shine = math.sin(math.pi * ramp(t, b.burst, b.end))
    breath = 0.7 + 0.2 * math.sin(2 * math.pi * t / BREATH)
    glow = min(1.0, breath + 0.3 * shine) * visible
    impact = FORCE[tier] * (1 - ramp(t, b.hit, b.hit + IMPACT)) ** 2 if t >= b.hit else 0.0
    return ToastState(ramp(t, 0, b.open), visible * (1 - icon), icon, box, text, glow, impact)


def _tension(tier: Tier, t: float) -> float:
    b = BEATS[tier]
    return ramp(t, b.charge, b.burst) ** 1.6 if t < b.burst else 0.0


def charge(tier: Tier, t: float) -> float:
    """How hard the card trembles and swells before it bursts."""
    return POWER[tier] * _tension(tier, t)


def fire(tier: Tier, t: float) -> float:
    """Height of the flames: they flare up with the trophy, calm down on the card and rage as it charges."""
    b = BEATS[tier]
    flare = ramp(t, 0, 0.2) * (1 - 0.6 * ramp(t, b.open, b.hit + 0.4))
    return BLAZE[tier] * max(flare, _tension(tier, t)) * (1 - ramp(t, b.burst, b.end))


def blast(tier: Tier, t: float) -> float:
    """Progress of the explosion, 0 before and after it."""
    k = (t - BEATS[tier].burst) / BLAST
    return max(k, 0.001) if 0 <= k < 1 else 0.0


def arrival(tier: Tier, t: float) -> Arrival:
    """The trophy grows toward the player, turns and lands at its size on the card."""
    opens, big = BEATS[tier].open, SIZE[tier]
    grow, land = ramp(t, 0, opens * 0.4), ramp(t, opens * 0.6, opens)
    scale = 0.5 + (big - 0.5) * ease_out(grow) + (1 - big) * ease_in(land)
    return Arrival(scale, TURN[tier] * (1 - ease_out(ramp(t, 0, opens))))


def border_light(tier: Tier, t: float) -> float:
    """Light around the screen: a pulse when the card opens, a rise while it charges, a blaze when it bursts."""
    b = BEATS[tier]
    if t >= b.burst:
        k = (1 - ramp(t, b.burst, b.burst + 0.75)) ** 1.4
    else:
        alive = 0.24 * ramp(t, b.hit, b.hit + 0.5)
        k = max(alive, 0.45 * ramp(t, b.hit - 0.12, b.hit) * (1 - ramp(t, b.hit, b.hit + 0.8)) ** 1.6, 0.6 * _tension(tier, t))
    return BORDER[tier] * k


def push(tier: Tier, t: float) -> float:
    """Kick that throws the layers of the border outward, the near ones farther."""
    b = BEATS[tier]
    at, force = (b.burst, 1.0) if t >= b.burst else (b.hit, 0.4)
    return POWER[tier] * force * (1 - ramp(t, at, at + 0.7)) ** 3 if t >= at else 0.0


def sway(t: float) -> tuple[float, float]:
    """Slow drift of the camera, -1..1 on each axis."""
    return math.sin(t * 1.5), math.sin(t * 1.1 + 0.8)
