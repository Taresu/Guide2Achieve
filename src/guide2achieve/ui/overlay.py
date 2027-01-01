"""Platinum banner and display queue."""

from __future__ import annotations

from collections import deque

from PySide6.QtCore import QElapsedTimer, QObject, QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient

from guide2achieve.core.presenter import TrophyNotification, demo_notification
from guide2achieve.core.reveal import ramp
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.overlay_base import Overlay, font
from guide2achieve.ui.toast import TrophyToast
from guide2achieve.ui.trophies import trophy_pixmap


class PlatinumBanner(Overlay):
    length = 7.0

    def __init__(self, n: TrophyNotification, speed: float = 1.0) -> None:
        super().__init__(n, 460, 200, speed)

    def target_pos(self) -> QPoint:
        c = self._geo().center()
        return QPoint(c.x() - self.width() // 2, c.y() - self.height() // 2)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(ramp(self.t, 0, 0.5) * (1 - ramp(self.t, self.length - 0.5, self.length)))
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        bg = QRadialGradient(r.center().x(), r.top(), r.width() * 0.7)
        bg.setColorAt(0, QColor(160, 180, 255, 110))
        bg.setColorAt(1, QColor(12, 16, 40, 252))
        p.setPen(QPen(QColor(180, 200, 255, 110), 1))
        p.setBrush(QColor(12, 16, 40, 252))
        p.drawRoundedRect(r, 14, 14)
        p.setBrush(QBrush(bg))
        p.drawRoundedRect(r, 14, 14)

        glow = QRectF(r.center().x() - 34, 14, 68, 68)
        halo = QRadialGradient(glow.center(), 34)
        halo.setColorAt(0, QColor(184, 200, 255, 160))
        halo.setColorAt(1, QColor(184, 200, 255, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(glow)
        medal = QRectF(r.center().x() - 30, 18, 60, 60)
        p.drawPixmap(medal.toRect(), trophy_pixmap(Tier.PLATINUM, 120))

        p.setPen(QColor(238, 243, 255))
        title = font(20, QFont.Bold)
        title.setLetterSpacing(QFont.PercentageSpacing, 112)
        p.setFont(title)
        p.drawText(QRectF(0, 80, self.width(), 28), Qt.AlignCenter, self.n.title)
        p.setFont(font(14, QFont.DemiBold))
        p.drawText(QRectF(16, 110, self.width() - 32, 22), Qt.AlignCenter, self.n.headline)
        p.setPen(QColor(255, 255, 255, 170))
        p.setFont(font(11))
        p.drawText(QRectF(24, 136, self.width() - 48, 44), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap,
                   self.n.detail)
        p.end()


RECENT = 10.0  # seconds a trophy that left can still be opened by the panel's shortcut


class NotificationQueue(QObject):
    opened = Signal(int, str)  # a click: the game and the achievement

    def __init__(self, sound=None, speed: float = 1.0, rumble=None) -> None:
        super().__init__()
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

    def _since_last(self) -> float:
        return self._last_clock.elapsed() / 1000

    def take_recent(self) -> tuple[int, str] | None:
        """The trophy on screen or that just left, once; its card leaves, as its details are about to open."""
        if self.current is not None:
            n = self.current.n
            if not n.appid:
                return None
            self.current.dismiss()
        else:
            n = self._last if self._last is not None and self._since_last() <= RECENT else None
        self._last = None
        return (n.appid, n.key) if n is not None else None

    def _next(self) -> None:
        if not self._items:
            self.current = None
            return
        n = self._items.popleft()
        if n.kind == "platinum":
            w: Overlay = PlatinumBanner(n, self._speed)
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
