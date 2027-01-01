"""The queue of notifications: one at a time, each with its sound."""

from __future__ import annotations

from collections import deque
from itertools import takewhile

from PySide6.QtCore import QElapsedTimer, QObject, QTimer, Signal

from guide2achieve.core.presenter import TrophyNotification, build_summary, demo_notification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.overlay_base import Overlay
from guide2achieve.ui.platinum import PlatinumScene
from guide2achieve.ui.toast import TrophyToast


ONE_BY_ONE = 3  # trophies waiting; more than that become a single notification
RECENT = 10.0  # seconds a trophy that left can still be opened by the panel's shortcut


class NotificationQueue(QObject):
    opened = Signal(int, str)  # a click: the game and the achievement
    platinum_shown = Signal(int)  # the game

    def __init__(self, sound=None, speed: float = 1.0, rumble=None, gamepad=None, keyboard: bool = True) -> None:
        super().__init__()
        self._gamepad = gamepad    # the Platinum is closed by holding a button
        self._keyboard = keyboard  # or Esc
        self._rumble = rumble
        self._sound = sound
        self._speed = speed
        self._items: deque[TrophyNotification] = deque()
        self.current: Overlay | None = None
        self.clickable = True
        self._last: TrophyNotification | None = None
        self._last_clock = QElapsedTimer()
        self._pause = QTimer(self)  # a breath between two notifications
        self._pause.setSingleShot(True)
        self._pause.setInterval(150)
        self._pause.timeout.connect(self._next)

    def enqueue(self, n: TrophyNotification) -> None:
        self._items.append(n)
        if self.current is not None:
            self.current.crowded = True
        if self.current is None and not self._pause.isActive():
            self._next()

    def pending(self) -> int:
        return len(self._items)

    def has_platinum(self) -> bool:
        """On screen or waiting."""
        shown = [self.current.n] if self.current is not None else []
        return any(n.kind == "platinum" for n in (*shown, *self._items))

    def _since_last(self) -> float:
        return self._last_clock.elapsed() / 1000

    def take_recent(self) -> tuple[int, str] | None:
        """The trophy on screen or that just left, once; its card leaves, as its details are about to open."""
        if self.current is not None:
            n = self.current.n
            if not n.appid or n.kind == "platinum":  # the Platinum leaves only when the player wants
                return None
            self.current.dismiss()
        else:
            n = self._last if self._last is not None and self._since_last() <= RECENT else None
        self._last = None
        return (n.appid, n.key) if n is not None else None

    def shutdown(self) -> None:
        """The app is closing: no key may arrive at what is being destroyed."""
        if isinstance(self.current, PlatinumScene):
            self.current.holding.stop()

    def _next(self) -> None:
        if not self._items:
            self.current = None
            return
        waiting = list(takewhile(lambda i: i.kind != "platinum", self._items))
        if len(waiting) > ONE_BY_ONE:
            for _ in waiting:
                self._items.popleft()
            n = build_summary(waiting)
        else:
            n = self._items.popleft()
        if n.kind == "platinum":
            w: Overlay = PlatinumScene(n, self._speed, self._gamepad, self._keyboard)
            w.closing.connect(self._on_farewell)
            if self.clickable:
                w.accept_clicks()
        else:
            w = TrophyToast(n, self._speed)
            if self.clickable:
                w.accept_clicks(opens=bool(n.appid))
                w.clicked.connect(lambda: self.opened.emit(n.appid, n.key))
        self.current = w
        w.crowded = bool(self._items)
        w.finished.connect(self._on_finished)
        if self._rumble is not None:
            w.impact.connect(lambda: self._rumble.play(n.tier))
        if self._sound is not None:
            self._sound.play(n.tier.value)
        w.start()
        if n.kind == "platinum" and n.appid:
            self.platinum_shown.emit(n.appid)

    def _on_farewell(self) -> None:
        if self._sound is not None:
            self._sound.fade_out("platinum")
            self._sound.play("platinum_close")

    def _on_finished(self) -> None:
        self._last = self.current.n if self.current is not None and self.current.n.appid else None
        self._last_clock.start()
        self.current = None
        self._pause.start()


def _demo(tiers: tuple[Tier, ...] = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)) -> None:  # manual check of look and sound
    from PySide6.QtWidgets import QApplication

    from guide2achieve.ui.sound import SoundPlayer, assets_dir

    app = QApplication.instance() or QApplication([])
    q = NotificationQueue(SoundPlayer(assets_dir() / "sounds"))
    for tier in tiers:
        q.enqueue(demo_notification(tier))
    watch = QTimer()
    watch.timeout.connect(lambda: app.quit() if q.current is None and not q.pending() else None)
    watch.start(1000)
    app.exec()
