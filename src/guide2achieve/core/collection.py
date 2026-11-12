"""Cálculos puros da Sala de Troféus: nível, listas e faixas de % (spec Sala §4.4)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import AchRow, GameRow

TROPHY_POINTS = {Tier.BRONZE: 15, Tier.SILVER: 30, Tier.GOLD: 90, Tier.PLATINUM: 300}
BANDS: list[tuple[str, float, float]] = [
    ("75–100%", 75, 100.0001), ("50–75%", 50, 75), ("25–50%", 25, 50), ("15–25%", 15, 25),
    ("10–15%", 10, 15), ("5–10%", 5, 10), ("3–5%", 3, 5), ("1–3%", 1, 3), ("0,5–1%", 0.5, 1),
    ("0,2–0,5%", 0.2, 0.5), ("0,1–0,2%", 0.1, 0.2), ("0–0,1%", 0, 0.1),
]
_MIN_PCT = 0.1


@dataclass(frozen=True)
class ProfileStats:
    by_tier: dict[Tier, int]
    platinums: int
    points: int
    level: int
    level_progress: float


def profile_stats(games: list[GameRow]) -> ProfileStats:
    by_tier = {t: sum(g.by_tier.get(t, (0, 0))[0] for g in games) for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)}
    platinums = sum(1 for g in games if g.total and g.unlocked == g.total)
    points = sum(TROPHY_POINTS[t] * n for t, n in by_tier.items()) + TROPHY_POINTS[Tier.PLATINUM] * platinums
    level = math.isqrt(points // 25) if points else 0
    while 25 * (level + 1) ** 2 <= points:
        level += 1
    lo, hi = 25 * level ** 2, 25 * (level + 1) ** 2
    return ProfileStats(by_tier, platinums, points, level, (points - lo) / (hi - lo))


def _in_progress(g: GameRow) -> bool:
    return 0 < g.unlocked < g.total


def closest_to_platinum(games: list[GameRow], limit: int | None = None) -> list[GameRow]:
    out = sorted((g for g in games if _in_progress(g)), key=lambda g: (-g.unlocked / g.total, g.name.casefold()))
    return out[:limit] if limit else out


def _effort(pending: list[AchRow]) -> float:
    return sum(-math.log(max(a.percent if a.percent is not None else _MIN_PCT, _MIN_PCT) / 100) for a in pending)


def _pending_by_game(achs: list[AchRow]) -> dict[int, list[AchRow]]:
    out: dict[int, list[AchRow]] = {}
    for a in achs:
        if a.unlocked_at is None:
            out.setdefault(a.appid, []).append(a)
    return out


def easiest_to_platinum(games: list[GameRow], achs: list[AchRow], limit: int | None = None) -> list[tuple[GameRow, float]]:
    pending = _pending_by_game(achs)
    out = sorted(((g, _effort(pending.get(g.appid, []))) for g in games if _in_progress(g)),
                 key=lambda x: (x[1], x[0].name.casefold()))
    return out[:limit] if limit else out


def rarest_unlocked(achs: list[AchRow], limit: int | None = None) -> list[AchRow]:
    out = sorted((a for a in achs if a.unlocked_at is not None and a.percent is not None), key=lambda a: a.percent)
    return out[:limit] if limit else out


def _pct_desc(a: AchRow) -> tuple:
    return (a.percent is None, -(a.percent or 0.0))


def next_by_game(games: list[GameRow], achs: list[AchRow], hidden: set[int]) -> list[tuple[GameRow, AchRow]]:
    pending = _pending_by_game(achs)
    out = []
    for g in closest_to_platinum(games):
        if g.appid in hidden or not pending.get(g.appid):
            continue
        out.append((g, min(pending[g.appid], key=_pct_desc)))
    return out


def easiest_overall(games: list[GameRow], achs: list[AchRow], started_only: bool = True,
                    hidden: set[int] = frozenset()) -> list[AchRow]:
    started = {g.appid for g in games if g.unlocked > 0}
    out = [a for a in achs if a.unlocked_at is None and a.appid not in hidden
           and (not started_only or a.appid in started)]
    return sorted(out, key=_pct_desc)


def in_bands(a: AchRow, selected: set[str]) -> bool:
    if not selected:
        return True
    if a.percent is None:
        return False
    return any(lo <= a.percent < hi for label, lo, hi in BANDS if label in selected)
