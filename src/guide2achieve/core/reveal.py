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
IMPACT = 0.45       # the jolt of light on the second hit
FORCE = {Tier.BRONZE: 0.5, Tier.SILVER: 0.75, Tier.GOLD: 1.0}  # a rarer trophy lands harder
ROLL = 1.5          # gold only: the drum roll that grows once the card is gone
SHAKE = 0.6         # how long that burst shakes the trophy
FAREWELL = 0.8      # from its burst to the end
BREATH = 1.8        # seconds per breath of the glow


@dataclass(frozen=True)
class Beats:
    open: float   # the box starts to open
    hit: float    # the box is open: second hit of the sound
    close: float  # the box starts to close
    end: float

    @property
    def back(self) -> float:
        """The box has shut and the trophy is whole again."""
        return self.close + SHUT

    @property
    def burst(self) -> float:
        """Gold only: the last blow, just before the trophy leaves."""
        return self.end - FAREWELL


BEATS = {
    Tier.BRONZE: Beats(1.1, 1.4, 6.4, 8.2),
    Tier.SILVER: Beats(1.3, 1.6, 6.8, 8.7),
    Tier.GOLD: Beats(1.7, 2.0, 7.5, 10.2),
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
    shut = b.back
    visible = ramp(t, 0, TROPHY_IN) * (1 - ramp(t, b.end - TROPHY_OUT, b.end))
    icon = ramp(t, b.open, b.hit) * (1 - ramp(t, b.close, shut))
    box = ease_out(ramp(t, b.open, b.hit)) * (1 - ease_in(ramp(t, b.close, shut)))
    text = ramp(t, b.hit, b.hit + TEXT_IN) * (1 - ramp(t, b.close, b.close + TEXT_OUT))
    shine = math.sin(math.pi * ramp(t, shut, b.end))
    breath = 0.7 + 0.2 * math.sin(2 * math.pi * t / BREATH)
    glow = min(1.0, breath + 0.3 * shine) * visible
    at = b.burst if tier is Tier.GOLD and t >= b.burst else b.hit
    impact = FORCE[tier] * (1 - ramp(t, at, at + IMPACT)) ** 2 if t >= at else 0.0
    return ToastState(ramp(t, 0, b.open), visible * (1 - icon), icon, box, text, glow, impact)


def arrival(tier: Tier, t: float) -> Arrival:
    """The trophy grows toward the player, turns, faces them for a moment and lands at its size on the card."""
    opens, big = BEATS[tier].open, SIZE.get(tier, 1.0)
    grow, land = ramp(t, 0, opens * 0.35), ramp(t, opens * 0.82, opens)
    scale = (0.5 + (big - 0.5) * ease_out(grow)) if big > 1 else 1.0
    scale += (1 - big) * ease_in(land)
    return Arrival(scale, TURN.get(tier, 0) * (1 - ease_out(ramp(t, 0, opens * 0.6))))


def edge_light(tier: Tier, t: float) -> float:
    """Light on the edge of the screen: bursts when the card opens and as the trophy leaves."""
    if tier is not Tier.GOLD:
        return 0.0
    b = BEATS[tier]
    return max(ramp(t, at - 0.12, at) * (1 - ramp(t, at, at + 0.75)) ** 1.6 for at in (b.hit, b.burst))


def shake(tier: Tier, t: float) -> tuple[float, float]:
    """Pixels everything jumps on gold's last blow: hard at first, still again in SHAKE seconds."""
    since = t - BEATS[tier].burst
    if tier is not Tier.GOLD or not 0 <= since < SHAKE:
        return 0.0, 0.0
    reach = 11 * (1 - since / SHAKE) ** 2
    return reach * math.cos(since * 88), 0.8 * reach * math.sin(since * 113 + 0.6)
