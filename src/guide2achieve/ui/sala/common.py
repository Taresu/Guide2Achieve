"""Utilidades compartilhadas pelas seções da Sala."""

from __future__ import annotations

from guide2achieve.core.panel_model import AchievementRow, PanelStats
from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import AchRow, GameRow

BG = "#0a1228"
STYLE = (
    "QWidget { color: #eef0f6; } QLabel { background: transparent; }"
    "QListView, QListWidget { background: transparent; border: none; }"
    "QCheckBox { color: #eef0f6; }"
    "QListWidget::item { border-radius: 8px; }"
    "QListWidget::item:selected { background: rgba(159,180,255,0.16); border: 2px solid #9fb4ff; color: #eef0f6; }"
    "QScrollBar:vertical, QScrollBar:horizontal { background: transparent; width: 8px; height: 8px; }"
    "QScrollBar::handle { background: rgba(255,255,255,0.25); border-radius: 4px; min-height: 24px; min-width: 24px; }"
    "QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }"
)
LINK = "color:#eef0f6; text-decoration:none;"


def stats_from_game(g: GameRow) -> PanelStats:
    pct = g.unlocked * 100 // g.total if g.total else 0
    by_tier = dict(g.by_tier)
    by_tier.setdefault(Tier.BRONZE, (0, 0))
    return PanelStats(g.unlocked, g.total, pct, by_tier)


def rows_from_achs(achs: list[AchRow]) -> list[AchievementRow]:
    return [AchievementRow(a.api_name, a.name, a.description, a.hidden, a.unlocked_at, a.percent,
                           a.tier, a.band, a.icon, a.icon_gray) for a in achs]


class CoverIcons:
    """Adapta CoverCache à interface path_for(appid, icon) usada pelo IconLoader."""

    def __init__(self, covers) -> None:
        self._covers = covers

    def path_for(self, appid: int, _icon: str):
        return self._covers.path_for(appid)
