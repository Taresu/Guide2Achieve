"""Sala de Troféus — O que desbloquear a seguir (estilo SteamVault)."""

from __future__ import annotations

from typing import Literal

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.core.collection import easiest_overall, next_by_game
from guide2achieve.core.tiers import format_percent
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons, stats_from_game
from guide2achieve.ui.tier_bar import TierBar

Mode = Literal["game", "overall"]


class _GameRowWidget(QWidget):
    def __init__(self, title: str, subtitle: str, stats, on_hide) -> None:
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        top = QHBoxLayout()
        t = QLabel(f"<b>{title}</b>")
        hide = QPushButton("✕")
        hide.setFixedWidth(28)
        hide.setFocusPolicy(Qt.NoFocus)
        hide.clicked.connect(on_hide)
        top.addWidget(t, 1)
        top.addWidget(hide)
        lay.addLayout(top)
        if stats is not None:
            bar = TierBar()
            bar.set_stats(stats)
            lay.addWidget(bar)
        lay.addWidget(QLabel(subtitle))


class NextView(QWidget):
    open_game = Signal(int)
    hide_game = Signal(int)

    def __init__(self, icons, covers) -> None:
        super().__init__()
        self.setStyleSheet(STYLE)
        self._icons = IconLoader(icons, 40)
        self._covers = IconLoader(CoverIcons(covers), 120)
        self.mode: Mode = "game"
        self.started_only = True
        self._games, self._achs, self._hidden = [], [], set()
        self._entries: list[tuple[int, str]] = []
        self._index = 0
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 16, 24, 16)
        bar = QHBoxLayout()
        self._modes = QLabel()
        self._modes.setTextFormat(Qt.RichText)
        self._modes.linkActivated.connect(lambda m: self.set_mode(m))
        self._started = QCheckBox(strings.NEXT_STARTED_ONLY)
        self._started.setChecked(True)
        self._started.toggled.connect(self.set_started_only)
        bar.addWidget(self._modes)
        bar.addStretch(1)
        bar.addWidget(self._started)
        lay.addLayout(bar)
        self._list = QListWidget()
        self._list.setIconSize(QSize(40, 40))
        self._list.itemActivated.connect(lambda _i: self._confirm())
        self._list.currentRowChanged.connect(lambda r: setattr(self, "_index", max(0, r)))
        lay.addWidget(self._list, 1)
        self._icons.ready.connect(self._refresh_icons)
        self._covers.ready.connect(self._refresh_icons)

    def set_data(self, games, achs, hidden: set[int]) -> None:
        self._games, self._achs, self._hidden = games, achs, set(hidden)
        self._index = 0
        self._rebuild()

    def set_mode(self, mode: Mode) -> None:
        self.mode = mode
        self._index = 0
        self._rebuild()

    def set_started_only(self, on: bool) -> None:
        self.started_only = bool(on)
        if self._started.isChecked() != self.started_only:
            self._started.setChecked(self.started_only)
        self._index = 0
        self._rebuild()

    def items_text(self) -> list[str]:
        return [label for _appid, label in self._entries]

    def hide_game_at(self, row: int) -> None:
        if 0 <= row < len(self._entries):
            appid = self._entries[row][0]
            self._hidden.add(appid)
            self.hide_game.emit(appid)
            self._rebuild()

    def _rebuild(self) -> None:
        self._modes.setText("&nbsp;&nbsp;&nbsp;".join(
            f'<a href="{k}" style="{LINK}">{"<b>[" + v + "]</b>" if k == self.mode else v}</a>'
            for k, v in (("game", strings.NEXT_BY_GAME), ("overall", strings.NEXT_OVERALL))))
        self._started.setVisible(self.mode == "overall")
        self._list.clear()
        self._entries = []
        if self.mode == "game":
            for g, a in next_by_game(self._games, self._achs, self._hidden):
                label = f"{g.name} · {a.name}"
                self._entries.append((g.appid, label))
                item = QListWidgetItem()
                item.setData(Qt.UserRole, (g.appid, ""))
                sub = strings.NEXT_GAME_LINE.format(pct=int(g.percent), left=g.total - g.unlocked, name=a.name)
                sub += f" ({format_percent(a.percent)})" if a.percent is not None else ""
                w = _GameRowWidget(g.name, sub, stats_from_game(g),
                                   lambda _c=False, i=len(self._entries) - 1: self.hide_game_at(i))
                item.setSizeHint(w.sizeHint())
                self._list.addItem(item)
                self._list.setItemWidget(item, w)
        else:
            started = {g.appid for g in self._games if g.unlocked > 0}
            for a in easiest_overall(self._games, self._achs, self.started_only, self._hidden):
                label = f"{a.game} · {a.name}"
                self._entries.append((a.appid, label))
                pct = format_percent(a.percent) if a.percent is not None else "—"
                item = QListWidgetItem(f"{a.name}  ·  {pct}\n{a.game}")
                item.setData(Qt.UserRole, (a.appid, a.icon_gray))
                self._list.addItem(item)
            del started
        if not self._entries:
            self._list.addItem(QListWidgetItem(strings.NEXT_EMPTY))
        else:
            self._list.setCurrentRow(min(self._index, len(self._entries) - 1))
        self._refresh_icons()

    def _refresh_icons(self) -> None:
        for i in range(self._list.count()):
            data = self._list.item(i).data(Qt.UserRole)
            if not data:
                continue
            appid, icon = data
            pm = self._icons.get(appid, icon) if icon else None
            if pm is not None:
                self._list.item(i).setIcon(pm)

    def _confirm(self) -> None:
        if self._entries:
            self.open_game.emit(self._entries[self._index][0])

    def handle_nav(self, action: NavAction) -> None:
        n = len(self._entries)
        if action is NavAction.UP and n:
            self._index = max(0, self._index - 1)
            self._list.setCurrentRow(self._index)
        elif action is NavAction.DOWN and n:
            self._index = min(n - 1, self._index + 1)
            self._list.setCurrentRow(self._index)
        elif action in (NavAction.LEFT, NavAction.RIGHT):
            self.set_mode("overall" if self.mode == "game" else "game")
        elif action is NavAction.SORT and self.mode == "overall":
            self.set_started_only(not self.started_only)
        elif action is NavAction.REVEAL_ALL and self.mode == "game":
            self.hide_game_at(self._index)
        elif action is NavAction.CONFIRM:
            self._confirm()
