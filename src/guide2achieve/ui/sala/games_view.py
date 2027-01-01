"""Trophy Room — Games: cover grid and game view (embedded panel)."""

from __future__ import annotations

from typing import Literal

from collections.abc import Callable

from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QListView, QStackedWidget, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.app.panel_data import PanelData
from guide2achieve.services.library_db import GameRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.panel import PanelWindow
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons, rows_from_achs, stats_from_game
from guide2achieve.ui.sala.hints import LEFT_RIGHT, UP_DOWN, Hint, confirm
from guide2achieve.ui.tier_bar import TIER_COLORS, remaining_color
from guide2achieve.core.panel_model import tier_segments

Sort = Literal["percent", "name", "playtime", "last"]
Filt = Literal["all", "with", "complete", "in_progress", "not_started"]
_SORTS: list[Sort] = ["percent", "name", "playtime", "last"]
CELL = QSize(236, 168)
COVER = QSize(220, 103)


class _GamesModel(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.games: list[GameRow] = []

    def set_games(self, games: list[GameRow]) -> None:
        self.beginResetModel()
        self.games = games
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.games)

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.UserRole and index.isValid():
            return self.games[index.row()]
        return None


class _Delegate(QStyledItemDelegate):
    def __init__(self, view: "GamesView") -> None:
        super().__init__(view)
        self._v = view

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return CELL

    def paint(self, p: QPainter, option, index) -> None:
        g: GameRow = index.data(Qt.UserRole)
        r = option.rect.adjusted(4, 4, -4, -4)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        selected = index.row() == self._v.current_index() and self._v.nav_focus
        p.setPen(QColor("#9fb4ff") if selected else Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawRoundedRect(r, 8, 8)
        cover = QRect(r.left() + 4, r.top() + 4, COVER.width(), COVER.height())
        pm = self._v.covers.get(g.appid, "cover")
        if pm is not None and not pm.isNull():
            p.drawPixmap(cover, pm)
        else:
            p.fillRect(cover, QColor(27, 47, 110))
        f = QFont()
        f.setPixelSize(13)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(238, 240, 246))
        p.drawText(QRect(r.left() + 6, cover.bottom() + 6, r.width() - 12, 18), Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(f).elidedText(g.name, Qt.ElideRight, r.width() - 12))
        # barra segmentada compacta
        bar = QRect(r.left() + 6, cover.bottom() + 30, r.width() - 70, 6)
        segs = tier_segments(stats_from_game(g))
        x = bar.left()
        for tier, share, done in segs:
            w = max(3, int(bar.width() * share) - 4)
            p.setPen(Qt.NoPen)
            p.setBrush(remaining_color(tier))
            p.drawRoundedRect(QRect(x, bar.top(), w, 6), 3, 3)
            if done:
                p.setBrush(QColor(TIER_COLORS[tier][0]))
                p.drawRoundedRect(QRect(x, bar.top(), max(3, int(w * done)), 6), 3, 3)
            x += w + 4
        f.setPixelSize(11)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 170))
        txt = f"{g.unlocked}/{g.total}" if g.total else "—"
        p.drawText(QRect(bar.right() + 6, bar.top() - 6, 58, 18), Qt.AlignRight | Qt.AlignVCenter, txt)
        p.restore()


class GamesView(QWidget):
    view_changed = Signal()  # a game was opened or closed
    left = Signal()  # the player went back from a game

    def __init__(self, icons, covers, seen=None, replay=None, busy: Callable[[], bool] = lambda: False) -> None:
        """`replay`: shows a finished game's Platinum; `busy`: one is on screen, and the keys that close it arrive here too."""
        super().__init__()
        self._busy = busy
        self.setStyleSheet(STYLE)
        self.covers = IconLoader(CoverIcons(covers), COVER.width())
        self.sort: Sort = "percent"
        self.descending = True
        self.filt: Filt = "all"
        self._all: list[GameRow] = []
        self._achs = []
        self._index = 0
        self.nav_focus = True  # False while the arrows move in the menu
        self._stack = QStackedWidget()
        grid_page = QWidget()
        gl = QVBoxLayout(grid_page)
        gl.setContentsMargins(24, 16, 24, 16)
        bar = QHBoxLayout()
        self._filters = QLabel()
        self._sortl = QLabel()
        for lbl in (self._filters, self._sortl):
            lbl.setTextFormat(Qt.RichText)
            lbl.linkActivated.connect(self._on_link)
        bar.addWidget(self._filters)
        bar.addStretch(1)
        bar.addWidget(self._sortl)
        gl.addLayout(bar)
        self._model = _GamesModel()
        self._grid = QListView()
        self._grid.setViewMode(QListView.IconMode)
        self._grid.setResizeMode(QListView.Adjust)
        self._grid.setMovement(QListView.Static)
        self._grid.setDragEnabled(False)  # capas não se arrastam
        self._grid.setDragDropMode(QListView.NoDragDrop)
        self._grid.setAcceptDrops(False)
        self._grid.setUniformItemSizes(True)
        self._grid.setGridSize(CELL)
        self._grid.setModel(self._model)
        self._grid.setItemDelegate(_Delegate(self))
        self._grid.setFocusPolicy(Qt.NoFocus)  # the window handles the keys
        self._grid.viewport().setCursor(Qt.PointingHandCursor)
        self._grid.clicked.connect(self._on_click)
        gl.addWidget(self._grid, 1)
        self.panel = PanelWindow(icons, embedded=True, seen=seen)
        self.panel.back_requested.connect(self._on_back)
        if replay is not None:
            self.panel.replay_requested.connect(replay)
        self._stack.addWidget(grid_page)
        self._stack.addWidget(self.panel)
        self._stack.currentChanged.connect(lambda _i: self.view_changed.emit())
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._stack)
        self.covers.ready.connect(self._grid.viewport().update)

    # ---------- dados ----------
    def set_data(self, games: list[GameRow], achs) -> None:
        self._all = games
        self._achs = achs
        self._apply()
        if self.showing_game():  # the open page has its own copy of the rows
            self.panel.update_data(self._panel_data(self.panel.data_appid()))

    def names(self) -> list[str]:
        return [g.name for g in self._model.games]

    def current_index(self) -> int:
        return self._index

    def set_filter(self, filt: Filt) -> None:
        self.filt = filt
        self._index = 0
        self._apply()

    def _apply(self) -> None:
        f = self.filt
        games = [g for g in self._all if f == "all"
                 or (f == "with" and g.total > 0)
                 or (f == "complete" and g.total and g.unlocked == g.total)
                 or (f == "in_progress" and 0 < g.unlocked < g.total)
                 or (f == "not_started" and g.total and g.unlocked == 0)]
        key = {"percent": lambda g: (g.percent, g.total > 0), "name": lambda g: g.name.casefold(),
               "playtime": lambda g: g.playtime_min, "last": lambda g: g.last_played}[self.sort]
        reverse = self.descending if self.sort != "name" else not self.descending
        games.sort(key=key, reverse=reverse)
        self._model.set_games(games)
        self._index = max(0, min(self._index, len(games) - 1))
        self._filters.setText("&nbsp;&nbsp;".join(
            f'<a href="filt:{k}" style="{LINK}">{"<b style='color:#9fb4ff'>" + v + "</b>" if k == self.filt else v}</a>'
            for k, v in strings.GAMES_FILTERS.items()))
        arrow = "↓" if self.descending else "↑"
        self._sortl.setText(f'<a href="sort" style="{LINK}">{strings.PANEL_SORT.format(label=strings.GAMES_SORTS[self.sort])}</a>'
                            f'&nbsp;<a href="dir" style="{LINK}">{arrow}</a>')
        self._grid.viewport().update()

    def _on_link(self, href: str) -> None:
        if href.startswith("filt:"):
            self.set_filter(href.split(":", 1)[1])
            return
        if href == "sort":
            self.sort = _SORTS[(_SORTS.index(self.sort) + 1) % len(_SORTS)]
        elif href == "dir":
            self.descending = not self.descending
        self._apply()

    # ---------- game ----------
    def _panel_data(self, appid: int | None) -> PanelData | None:
        game = next((g for g in self._all if g.appid == appid), None)
        if game is None:
            return None
        return PanelData(game.appid, game.name, rows_from_achs([a for a in self._achs if a.appid == appid]), False)

    def open_game(self, appid: int) -> None:
        data = self._panel_data(appid)
        if data is None:
            return
        self.panel.show_data(data)
        self._stack.setCurrentWidget(self.panel)
        self.panel.setFocus()

    def show_grid(self) -> None:
        self._stack.setCurrentIndex(0)

    def _on_back(self) -> None:
        if not self._busy():
            self.show_grid()
            self.left.emit()

    def showing_game(self) -> bool:
        return self._stack.currentWidget() is self.panel

    # ---------- navigation ----------
    def _cols(self) -> int:
        return max(1, self._grid.viewport().width() // CELL.width())

    def _on_click(self, idx) -> None:
        self._select(idx.row())
        self.open_game(self._model.games[idx.row()].appid)

    def _select(self, i: int) -> None:
        n = len(self._model.games)
        if n:
            self._index = max(0, min(n - 1, i))
            self._grid.scrollTo(self._model.index(self._index))
            self._grid.viewport().update()

    def nav_enter(self) -> None:
        self.nav_focus = True
        self._grid.viewport().update()

    def nav_leave(self) -> None:
        self.nav_focus = False
        self._grid.viewport().update()

    def nav_hints(self) -> list[Hint]:
        if self.showing_game():
            return [(UP_DOWN, strings.NAV_MOVE), confirm(strings.NAV_DETAILS), (LEFT_RIGHT, strings.NAV_FILTER),
                    ((NavAction.SORT,), strings.NAV_SORT), ((NavAction.REVERSE,), strings.NAV_REVERSE),
                    ((NavAction.REVEAL_ALL,), strings.NAV_REVEAL)]
        return [(UP_DOWN, strings.NAV_MOVE), confirm(), ((NavAction.REVEAL_ALL,), strings.NAV_FILTER),
                ((NavAction.SORT,), strings.NAV_SORT), ((NavAction.REVERSE,), strings.NAV_REVERSE)]

    def handle_nav(self, action: NavAction) -> bool:
        if self.showing_game():
            self.panel.handle_nav(action)
            return True
        cols = self._cols()
        if action is NavAction.BACK or (action is NavAction.LEFT and self._index % cols == 0):
            return False
        moves = {NavAction.LEFT: -1, NavAction.RIGHT: 1, NavAction.UP: -cols, NavAction.DOWN: cols}
        if action in moves:
            self._select(self._index + moves[action])
        elif action is NavAction.CONFIRM and self._model.games:
            self.open_game(self._model.games[self._index].appid)
        elif action is NavAction.SORT:
            self._on_link("sort")
        elif action is NavAction.REVERSE:
            self._on_link("dir")
        elif action is NavAction.REVEAL_ALL:
            keys = list(strings.GAMES_FILTERS)
            self.set_filter(keys[(keys.index(self.filt) + 1) % len(keys)])
        return True
