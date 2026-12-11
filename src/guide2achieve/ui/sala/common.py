"""Utilities shared by the Trophy Room sections."""

from __future__ import annotations

from guide2achieve import strings
from guide2achieve.core.panel_model import AchievementRow, PanelStats
from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import AchRow, GameRow

BG = "#0a1228"
from guide2achieve.ui.scrollbar import SCROLLBAR_STYLE

STYLE = (
    "QWidget { color: #eef0f6; } QLabel { background: transparent; }"
    "QListView, QListWidget { background: transparent; border: none; }"
    "QCheckBox { color: #eef0f6; }"
    "QListWidget::item { border-radius: 8px; }"
    "QListWidget::item:selected { background: rgba(159,180,255,0.16); border: 2px solid #9fb4ff; color: #eef0f6; }"
    "QScrollBar:horizontal { background: transparent; height: 8px; }"
    "QScrollBar::handle:horizontal { background: rgba(255,255,255,0.25); border-radius: 4px; min-width: 24px; }"
    "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }"
) + SCROLLBAR_STYLE
LINK = "color:#eef0f6; text-decoration:none;"


def stats_from_game(g: GameRow) -> PanelStats:
    pct = g.unlocked * 100 // g.total if g.total else 0
    by_tier = dict(g.by_tier)
    by_tier.setdefault(Tier.BRONZE, (0, 0))
    return PanelStats(g.unlocked, g.total, pct, by_tier)


def rows_from_achs(achs: list[AchRow]) -> list[AchievementRow]:
    return [AchievementRow(a.api_name, a.name, a.description, a.hidden, a.unlocked_at, a.percent,
                           a.tier, a.band, a.icon, a.icon_gray, a.progress) for a in achs]


def progress_text(a) -> str:
    """`37/100`, with a mark when the player keeps the count by hand."""
    prog = getattr(a, "progress", None)
    if prog is None or a.unlocked_at is not None:
        return ""
    return f"{prog.text()} {strings.PROGRESS_MANUAL_MARK}" if prog.source == "manual" else prog.text()


class CoverIcons:
    """Adapts CoverCache to the path_for(appid, icon) interface used by IconLoader."""

    def __init__(self, covers) -> None:
        self._covers = covers

    def path_for(self, appid: int, _icon: str):
        return self._covers.path_for(appid)


def desc_visible(a: AchRow, revealed: set[tuple[int, str]], reveal_all: bool) -> bool:
    """A hidden achievement still locked keeps its description until the player reveals it."""
    return reveal_all or not a.hidden or a.unlocked_at is not None or (a.appid, a.api_name) in revealed


def shown_description(a: AchRow, revealed: set[tuple[int, str]], reveal_all: bool) -> str:
    if not desc_visible(a, revealed, reveal_all):
        return strings.SALA_SECRET
    return a.description or (strings.SALA_SECRET_UNKNOWN if a.hidden else "")


def shown_name(a: AchRow, revealed: set[tuple[int, str]], reveal_all: bool) -> str:
    return a.name if desc_visible(a, revealed, reveal_all) else strings.SECRET_NAME


def secrets_link(reveal_all: bool) -> str:
    text = strings.SALA_HIDE_SECRETS if reveal_all else strings.SALA_REVEAL_SECRETS
    return f'<a href="secrets" style="{LINK}">{text}</a>'
