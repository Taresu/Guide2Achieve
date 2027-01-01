"""Pure Trophy Room calculations: level, lists and % ranges."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from guide2achieve.core.panel_model import fold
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


def rarest_varied(achs: list[AchRow], limit: int, per_game: int = 2) -> list[AchRow]:
    """The rarest unlocks, with at most `per_game` from each game."""
    out: list[AchRow] = []
    used: dict[int, int] = {}
    for a in rarest_unlocked(achs):
        if used.get(a.appid, 0) < per_game:
            used[a.appid] = used.get(a.appid, 0) + 1
            out.append(a)
            if len(out) == limit:
                break
    return out


def latest_unlocked(achs: list[AchRow], limit: int) -> list[AchRow]:
    return sorted((a for a in achs if a.unlocked_at), key=lambda a: a.unlocked_at, reverse=True)[:limit]


def unlocked_since(achs: list[AchRow], since: float) -> int:
    return sum(1 for a in achs if a.unlocked_at and a.unlocked_at >= since)


@dataclass(frozen=True)
class CurrentGame:
    game: GameRow
    easiest: list[AchRow]  # what is still locked, most common first


def current_game(games: list[GameRow], achs: list[AchRow], easiest: int = 3) -> CurrentGame | None:
    """The unfinished game played last; an unlock counts as playing, as the library only knows playtime from a sync."""
    active = {g.appid: g.last_played for g in games}
    for a in achs:
        if a.unlocked_at and a.appid in active:
            active[a.appid] = max(active[a.appid], a.unlocked_at)
    open_games = [g for g in games if g.unlocked < g.total and active[g.appid] > 0]
    if not open_games:
        return None
    game = max(open_games, key=lambda g: active[g.appid])
    pending = [a for a in achs if a.appid == game.appid and a.unlocked_at is None]
    # hidden ones come last: a concealed goal is no help in choosing what to do
    return CurrentGame(game, sorted(pending, key=lambda a: (a.hidden, *_pct_desc(a)))[:easiest])


@dataclass(frozen=True)
class PlatinumReach:
    game: GameRow
    missing: int
    hardest: float | None  # lowest global % still locked (None = unknown)


def platinum_in_reach(games: list[GameRow], achs: list[AchRow], limit: int) -> list[PlatinumReach]:
    """Started games by the estimated effort of everything still missing."""
    pending = _pending_by_game(achs)
    out = []
    for g, _effort_left in easiest_to_platinum(games, achs, limit):
        pcts = [a.percent for a in pending.get(g.appid, [])]
        out.append(PlatinumReach(g, g.total - g.unlocked, None if None in pcts or not pcts else min(pcts)))
    return out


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


TrophyOrder = Literal["count", "name", "date"]


@dataclass(frozen=True)
class GameTrophies:
    appid: int
    game: str
    rows: tuple[AchRow, ...]


def trophies_by_game(achs: list[AchRow], tier: Tier, order: TrophyOrder = "count", query: str = "") -> list[GameTrophies]:
    """Trophies of `tier` already won, by game, the rarest first; `date` puts the newest first instead."""
    q = fold(query.strip())
    found: dict[int, list[AchRow]] = {}
    for a in achs:
        if a.unlocked_at is not None and a.tier is tier and (
                not q or q in fold(a.game) or q in fold(a.name) or q in fold(a.description)):
            found.setdefault(a.appid, []).append(a)

    def newest(a: AchRow) -> int:
        return -(a.unlocked_at or 0)

    def rarest(a: AchRow) -> tuple:
        return a.percent is None, a.percent or 0.0, a.name.casefold()

    groups = [GameTrophies(appid, rows[0].game, tuple(sorted(rows, key=newest if order == "date" else rarest)))
              for appid, rows in found.items()]
    groups.sort(key=lambda g: g.game.casefold())
    if order == "count":
        groups.sort(key=lambda g: -len(g.rows))
    elif order == "date":
        groups.sort(key=lambda g: newest(g.rows[0]))
    return groups
