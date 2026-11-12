"""Transforma eventos em conteúdo de notificação (spec §5.9)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from guide2achieve import strings
from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.tiers import Tier, band_for, format_percent, tier_for


@dataclass(frozen=True)
class TrophyNotification:
    kind: Literal["trophy", "platinum"]
    title: str
    headline: str
    detail: str
    tier: Tier
    icon_path: Path | None
    description: str = ""


def build_trophy(ev: UnlockEvent, percentages: dict[str, float], lang: str,
                 icon_path: Path | None) -> TrophyNotification:
    pct = percentages.get(ev.api_name)
    tier = tier_for(pct)
    band = band_for(pct)
    parts = [tier.label, band.label if band else "", format_percent(pct) if pct is not None else ""]
    title = ev.achievement.name(lang) if ev.achievement else ev.api_name
    description = ev.achievement.desc(lang) if ev.achievement else ""
    return TrophyNotification("trophy", title, strings.TROPHY_HEADLINE,
                              strings.DETAIL_SEP.join(p for p in parts if p), tier, icon_path, description)


def build_platinum(ev: PlatinumEvent, game_name: str,
                   percentages: dict[str, float]) -> TrophyNotification:
    parts = [strings.PLATINUM_COUNT.format(n=ev.total)]
    if percentages:
        parts.append(strings.PLATINUM_RARITY.format(pct=format_percent(min(percentages.values()))))
    return TrophyNotification("platinum", strings.PLATINUM_TITLE, game_name,
                              strings.DETAIL_SEP.join(parts), Tier.PLATINUM, None)
