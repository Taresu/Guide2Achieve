"""Pure panel model: rows, statistics and list items."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Literal

from guide2achieve import strings
from guide2achieve.core.progress import Progress
from guide2achieve.core.tiers import RarityBand, Tier, band_for, tier_for
from guide2achieve.steam.schema import AchievementDef
from guide2achieve.steam.userstats import Unlocks

SECTION_ORDER = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)  # easiest first
RECENT = "recent"  # key of the "recently unlocked" section in `collapsed`
RECENT_LIMIT = 3


@dataclass(frozen=True)
class AchievementRow:
    api_name: str
    name: str
    desc: str
    hidden: bool
    unlocked_at: int | None
    percent: float | None
    tier: Tier
    band: RarityBand | None
    icon: str
    icon_gray: str
    progress: Progress | None = None


@dataclass(frozen=True)
class PanelStats:
    unlocked: int
    total: int
    percent: int
    by_tier: dict[Tier, tuple[int, int]]


class Filter(Enum):
    ALL = "all"
    PENDING = "pending"
    UNLOCKED = "unlocked"
    HIDDEN = "hidden"

    @property
    def label(self) -> str:
        return strings.FILTER_LABELS[self.name]


class Sort(Enum):
    DEFAULT = "default"
    RARITY = "rarity"
    DATE = "date"
    NAME = "name"

    @property
    def label(self) -> str:
        return strings.SORT_LABELS[self.name]


@dataclass(frozen=True)
class ViewItem:
    kind: Literal["section", "row"]
    tier: Tier
    row: AchievementRow | None = None
    count: tuple[int, int] | None = None
    collapsed: bool = False
    recent: bool = False  # belongs to the "recently unlocked" section (the row also stays in its tier)
    new: bool = False     # unlocked since the player last looked


def build_rows(defs: list[AchievementDef], unlocks: Unlocks, percentages: dict[str, float], lang: str,
               progress: dict[str, Progress] | None = None) -> list[AchievementRow]:
    progress = progress or {}
    rows = []
    for d in defs:
        pct = percentages.get(d.api_name)
        rows.append(AchievementRow(
            api_name=d.api_name, name=d.name(lang), desc=d.desc(lang), hidden=d.hidden,
            unlocked_at=unlocks.get((d.stat_id, d.bit)), percent=pct,
            tier=tier_for(pct), band=band_for(pct), icon=d.icon, icon_gray=d.icon_gray,
            progress=progress.get(d.api_name),
        ))
    return rows


def panel_stats(rows: list[AchievementRow]) -> PanelStats:
    unlocked = sum(r.unlocked_at is not None for r in rows)
    by_tier = {t: (sum(r.unlocked_at is not None for r in rows if r.tier is t),
                   sum(r.tier is t for r in rows)) for t in SECTION_ORDER}
    pct = unlocked * 100 // len(rows) if rows else 0
    return PanelStats(unlocked, len(rows), pct, by_tier)


def _fold(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in norm if not unicodedata.combining(c)).strip()


def is_desc_visible(row: AchievementRow, revealed: set[str], reveal_all: bool) -> bool:
    return (not row.hidden) or row.unlocked_at is not None or reveal_all or row.api_name in revealed


def _matches(row: AchievementRow, q: str, revealed: set[str], reveal_all: bool) -> bool:
    if not q:
        return True
    hay = _fold(row.name)
    hay += " " + _fold(row.band.label if row.band else strings.RARITY_UNKNOWN)
    if is_desc_visible(row, revealed, reveal_all):
        hay += " " + _fold(row.desc)
    return q in hay


def _passes(row: AchievementRow, filt: Filter) -> bool:
    done = row.unlocked_at is not None
    return {Filter.ALL: True, Filter.PENDING: not done,
            Filter.UNLOCKED: done, Filter.HIDDEN: row.hidden}[filt]


def matches_rarity(row: AchievementRow, rarity: str) -> bool:
    return not rarity or (row.band.value if row.band else "unknown") == rarity


def _sort_key(sort: Sort):
    def pct_desc(r):  # locked: easiest (highest %) first; no % at the end
        return -(r.percent if r.percent is not None else -1.0)

    if sort is Sort.RARITY:
        return lambda r: (r.percent is None, r.percent or 0.0)
    if sort is Sort.DATE:
        return lambda r: (r.unlocked_at is None, -(r.unlocked_at or 0), pct_desc(r))
    if sort is Sort.NAME:
        return lambda r: _fold(r.name)
    return pct_desc  # default: global % descending, unlocked and locked together


_NATURAL_DESC = {Sort.DEFAULT: True, Sort.RARITY: False, Sort.DATE: True, Sort.NAME: False}


def is_descending(sort: Sort, reverse: bool) -> bool:
    """Effective sort direction (each mode has a natural direction)."""
    return _NATURAL_DESC[sort] != reverse


def view_items(rows: list[AchievementRow], filt: Filter, sort: Sort, query: str,
               collapsed: set[Tier | str], revealed: set[str], reveal_all: bool,
               reverse: bool = False, rarity: str = "", recent: int = 0,
               new_since: int | None = None) -> list[ViewItem]:
    """`recent`: size of the "recently unlocked" section, shown only in the default view (0 = none).

    `new_since`: unlocks after this time are marked as new (None = mark nothing).
    """
    def is_new(r: AchievementRow) -> bool:
        return new_since is not None and (r.unlocked_at or 0) > new_since

    q = _fold(query)
    kept = [r for r in rows if _passes(r, filt) and _matches(r, q, revealed, reveal_all)
            and matches_rarity(r, rarity)]
    items: list[ViewItem] = []
    if recent and filt is Filter.ALL and sort is Sort.DEFAULT and not reverse and not q and not rarity:
        latest = sorted((r for r in rows if r.unlocked_at), key=lambda r: r.unlocked_at, reverse=True)[:recent]
        if latest:
            closed = RECENT in collapsed
            items.append(ViewItem("section", latest[0].tier, collapsed=closed, recent=True))
            if not closed:
                items.extend(ViewItem("row", r.tier, row=r, recent=True, new=is_new(r)) for r in latest)
    for tier in SECTION_ORDER:
        group = sorted((r for r in kept if r.tier is tier), key=_sort_key(sort))
        if not group:
            continue
        if reverse:
            group.reverse()
        tier_rows = [r for r in rows if r.tier is tier and matches_rarity(r, rarity)]
        count = (sum(r.unlocked_at is not None for r in tier_rows), len(tier_rows))
        is_collapsed = tier in collapsed
        items.append(ViewItem("section", tier, count=count, collapsed=is_collapsed))
        if not is_collapsed:
            items.extend(ViewItem("row", tier, row=r, new=is_new(r)) for r in group)
    if not rarity and rows and all(r.unlocked_at is not None for r in rows):
        items.append(ViewItem("section", Tier.PLATINUM, count=(1, 1)))
    return items


def format_unlock_date(ts: int) -> str:
    if not ts:
        return strings.UNLOCKED_NO_DATE
    return strings.UNLOCKED_ON.format(date=datetime.fromtimestamp(ts).strftime(strings.DATE_FORMAT))


def format_date(ts: int) -> str:
    return datetime.fromtimestamp(ts).strftime(strings.DATE_FORMAT) if ts else "—"


def format_ago(ts: int, now: float, plain: bool = False) -> str:
    """`5 min ago`; the date once it is a week old (`plain`: without "Unlocked on", when a title already says it)."""
    minutes = int(max(0, now - ts)) // 60
    if not ts or minutes >= 7 * 24 * 60:
        return format_date(ts) if plain else format_unlock_date(ts)
    if minutes < 1:
        return strings.AGO_NOW
    if minutes < 60:
        return strings.AGO_MINUTES.format(n=minutes)
    if minutes < 24 * 60:
        return strings.AGO_HOURS.format(n=minutes // 60)
    return strings.AGO_DAYS.format(n=minutes // (24 * 60))


def tier_segments(stats: PanelStats) -> list[tuple[Tier, float, float]]:
    """(tier, share of the total, unlocked fraction within the tier) — for the segmented bar."""
    if not stats.total:
        return []
    out = []
    for tier in SECTION_ORDER:
        got, total = stats.by_tier.get(tier, (0, 0))
        if total:
            out.append((tier, total / stats.total, got / total))
    return out

fold = _fold  # also used by the Trophy Room
