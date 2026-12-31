"""Trophy Room — "Recent": unlocked achievements of every game, newest first."""

from __future__ import annotations

import time

from PySide6.QtCore import QTimer

from guide2achieve import strings
from guide2achieve.core.panel_model import format_ago
from guide2achieve.services.library_db import AchRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.hints import UP_DOWN, Hint, confirm
from guide2achieve.ui.sala.missing_view import MissingView

_NAV = (NavAction.UP, NavAction.DOWN, NavAction.CONFIRM, NavAction.REVERSE)


class RecentView(MissingView):
    """The achievement list fixed on "unlocked, by date", with how long ago each one was unlocked."""

    def __init__(self, icons) -> None:
        super().__init__(icons)
        self.filt, self.sort = "unlocked", "date"
        for w in (self._tabs, self._sortl, self._modes, self._secrets, *self._chips.values()):
            w.hide()
        self._clock = QTimer(self)  # keeps "5 min ago" true while the page stays open
        self._clock.setInterval(30_000)
        self._clock.timeout.connect(self._list.viewport().update)
        self._clock.start()
        self._refresh()

    def date_text_for(self, a: AchRow) -> str:
        return format_ago(a.unlocked_at or 0, time.time(), plain=True)

    def sort_by(self, _key: str) -> None:
        """Always by date: the column titles only name the columns."""

    def nav_hints(self) -> list[Hint]:
        return [(UP_DOWN, strings.NAV_MOVE), confirm(), ((NavAction.REVERSE,), strings.NAV_REVERSE)]

    def handle_nav(self, action: NavAction) -> bool:
        return action in _NAV and super().handle_nav(action)
