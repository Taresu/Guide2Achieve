"""The story of a finished game, told by the Platinum. What isn't known is left out."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from guide2achieve.core.panel_model import AchievementRow
from guide2achieve.steam.playtime import Sessions

RAREST = 3


@dataclass(frozen=True)
class Rare:
    name: str
    percent: float
    icon: Path | None


@dataclass(frozen=True)
class Journey:
    unlocked: int
    minutes: int | None
    days: int | None      # from the first achievement to the last, both included
    launches: int | None
    rarest: tuple[Rare, ...]
    first: tuple[str, int] | None
    last: tuple[str, int] | None
    total: int = 0        # achievements the game has

    @property
    def complete(self) -> bool:
        return 0 < self.total == self.unlocked


def is_complete(rows: list[AchievementRow]) -> bool:
    return bool(rows) and all(r.unlocked_at is not None for r in rows)


def build_journey(rows: list[AchievementRow], minutes: int | None, sessions: Sessions | None,
                  icon_for: Callable[[str], Path | None]) -> Journey | None:
    won = [r for r in rows if r.unlocked_at is not None]
    if not won:
        return None
    dated = sorted((r for r in won if r.unlocked_at), key=lambda r: r.unlocked_at)  # 0: Steam lost the date
    first, last = (dated[0], dated[-1]) if dated else (None, None)
    days = (date.fromtimestamp(last.unlocked_at) - date.fromtimestamp(first.unlocked_at)).days + 1 if dated else None
    # the log only knows this computer since it began: a part of the story would be a wrong number
    covered = sessions is not None and sessions.count > 0 and first is not None and sessions.since <= first.unlocked_at
    rarest = sorted((r for r in won if r.percent is not None), key=lambda r: r.percent)[:RAREST]
    return Journey(len(won), minutes or None, days, sessions.count if covered else None,
                   tuple(Rare(r.name, r.percent, icon_for(r.icon)) for r in rarest),
                   (first.name, first.unlocked_at) if dated else None,
                   (last.name, last.unlocked_at) if len(dated) > 1 else None, len(rows))
