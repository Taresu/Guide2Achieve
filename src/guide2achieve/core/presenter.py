"""Turns events into notification content."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from guide2achieve import strings
from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.journey import Journey
from guide2achieve.core.tiers import Tier, band_for, format_percent, tier_for


@dataclass(frozen=True)
class TrophyNotification:
    kind: Literal["trophy", "summary", "platinum"]
    title: str
    headline: str  # the game, on the Platinum; empty on trophies
    detail: str
    tier: Tier
    icon_path: Path | None
    appid: int = 0  # 0: nothing to open
    key: str = ""   # the achievement: its API name or the file name of its picture
    percent: float | None = None  # of players who have it
    journey: Journey | None = None  # on the Platinum: the story of the game
    stay: float | None = None  # on the Platinum: seconds until it leaves alone; None waits for the player


def _rarity_detail(pct: float | None) -> str:
    """The same words as the side panel; the tier is already told by the trophy."""
    band = band_for(pct)
    parts = [band.label if band else strings.RARITY_UNKNOWN, format_percent(pct) if pct is not None else ""]
    return strings.DETAIL_SEP.join(p for p in parts if p)


def build_trophy(ev: UnlockEvent, percentages: dict[str, float], lang: str,
                 icon_path: Path | None) -> TrophyNotification:
    pct = percentages.get(ev.api_name)
    title = ev.achievement.name(lang) if ev.achievement else ev.api_name
    return TrophyNotification("trophy", title, "",
                              _rarity_detail(pct), tier_for(pct), icon_path, ev.appid, ev.api_name, pct)


def build_platinum(ev: PlatinumEvent, game_name: str,
                   percentages: dict[str, float], journey: Journey | None = None, won_at: int | None = None,
                   stay: float | None = None) -> TrophyNotification:
    """`won_at`: when it was earned, for one shown again."""
    parts = [strings.PLATINUM_COUNT.format(n=ev.total)]
    if won_at:
        parts.insert(0, strings.PLATINUM_WON.format(date=datetime.fromtimestamp(won_at).strftime(strings.DATE_FORMAT)))
    if percentages:
        parts.append(strings.PLATINUM_RARITY.format(pct=format_percent(min(percentages.values()))))
    return TrophyNotification("platinum", strings.PLATINUM_TITLE, game_name,
                              strings.DETAIL_SEP.join(parts), Tier.PLATINUM, None, ev.appid, journey=journey, stay=stay)


def build_summary(items: list[TrophyNotification]) -> TrophyNotification:
    """Many trophies at once as a single notification, with the entrance of the highest. It opens the rarest."""
    counts = [(t, sum(n.tier is t for n in items)) for t in (Tier.GOLD, Tier.SILVER, Tier.BRONZE)]
    counts = [(t, c) for t, c in counts if c]
    rarest = min(items, key=lambda n: 100.0 if n.percent is None else n.percent)
    return TrophyNotification("summary", strings.SUMMARY_TITLE.format(n=len(items)), "",
                              strings.DETAIL_SEP.join(f"{c} {t.label}" for t, c in counts), counts[0][0], None,
                              rarest.appid, rarest.key)


_DEMO_PERCENT = {Tier.BRONZE: 62.0, Tier.SILVER: 12.4, Tier.GOLD: 0.8}


def demo_notification(tier: Tier, icon_path: Path | None = None) -> TrophyNotification:
    """A sample of each tier, to see and hear it from the tray."""
    if tier is Tier.PLATINUM:
        return TrophyNotification("platinum", strings.PLATINUM_TITLE, strings.DEMO_PLATINUM_GAME,
                                  strings.DEMO_PLATINUM_DETAIL, tier, None)
    game = icon_path.parent.name if icon_path else ""  # pictures are kept in one folder per game
    appid, key = (int(game), icon_path.name) if game.isdecimal() else (0, "")
    pct = _DEMO_PERCENT[tier]
    return TrophyNotification("trophy", strings.DEMO_TROPHY_TITLE, "", _rarity_detail(pct), tier, icon_path, appid, key, pct)
