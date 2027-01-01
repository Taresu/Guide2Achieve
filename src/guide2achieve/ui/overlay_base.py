"""Base of the windows drawn over the game: focusless, click-through and driven by a clock."""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QElapsedTimer, QEvent, QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import QWidget

from guide2achieve.core.presenter import TrophyNotification

log = logging.getLogger(__name__)

FRAME_MS = 16
TOP_FRAMES = 12  # how often it returns to the top: five times a second


def font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def fit_scale(wanted: float, w: int, h: int, screen_w: int, screen_h: int, share: float = 1.0) -> float:
    """How much bigger to draw a `w`×`h` design: `wanted` at 1080p, in proportion above it, never past the screen."""
    return min(wanted * max(1.0, screen_h / 1080), share * screen_w / w, share * screen_h / h)


def scaled(r: QRectF, k: float) -> QRectF:
    return QRectF(r.x() * k, r.y() * k, r.width() * k, r.height() * k)


def make_click_through(w: QWidget) -> None:
    """Frameless, translucent, always on top, without focus; clicks go to the game."""
    flags = (Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
             | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
    if sys.platform.startswith("linux") and QGuiApplication.platformName() == "xcb":
        flags |= Qt.X11BypassWindowManagerHint
    w.setWindowFlags(flags)
    w.setAttribute(Qt.WA_TranslucentBackground)
    w.setAttribute(Qt.WA_ShowWithoutActivating)


class Overlay(QWidget):
    """Frameless, translucent, always-on-top, focusless, click-through window.

    Each frame shows the moment the clock says, so after a stall it jumps ahead and stays with the sound.
    """

    finished = Signal()
    impact = Signal()  # the moment the trophy lands, once
    hit: float | None = None
    hold: tuple[float, float] | None = None  # the stretch that can be skipped when others wait
    crowded = False
    length: float | None = None  # seconds; None = stays until told to close

    def __init__(self, n: TrophyNotification, w: int, h: int, speed: float = 1.0) -> None:
        super().__init__(None)
        make_click_through(self)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.n = n
        self.t = 0.0
        self._speed = speed
        self._skipped = 0.0
        self._frames = 0
        self._clock = QElapsedTimer()
        self._painted = False
        self._over = False
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.setInterval(FRAME_MS)
        self._timer.timeout.connect(self._tick)
        self.setFixedSize(w, h)

    def event(self, e: QEvent) -> bool:
        if e.type() == QEvent.Type.Paint:
            self._painted = True
        return super().event(e)

    def _geo(self) -> QRect:
        return QGuiApplication.primaryScreen().availableGeometry()

    def target_pos(self) -> QPoint:  # pragma: no cover - overridden
        raise NotImplementedError

    def start(self) -> None:
        pos, screen = self.target_pos(), QGuiApplication.primaryScreen()
        self.move(pos)
        self._clock.start()
        self._timer.start()
        self.show()
        self.to_top()
        log.info("shown: %s %r at %d,%d (%dx%d), screen %s", self.n.kind, self.n.title, pos.x(), pos.y(),
                 self.width(), self.height(), screen.name())

    def elapsed(self) -> float:
        return self._clock.elapsed() / 1000 * self._speed if self._clock.isValid() else 0.0

    def seek(self, t: float) -> None:
        """Shows the moment `t`, in seconds."""
        self.t = t
        self.update()

    def _tick(self) -> None:
        t = self.elapsed() + self._skipped
        if self.crowded and self.hold is not None and self.hold[0] <= t < self.hold[1]:
            self._skipped += self.hold[1] - t
            t = self.hold[1]
        if self.hit is not None and t >= self.hit:
            self.hit = None
            self.impact.emit()
        if self.length is not None and t >= self.length:
            self._done()
        else:
            self.seek(t)
            self._frames += 1
            if self._frames % TOP_FRAMES == 0:
                self.to_top()

    def to_top(self) -> None:
        """Above whatever opened or was raised since."""
        self.raise_()

    def dismiss(self) -> None:
        self._done()

    def _done(self) -> None:
        if self._over:
            return
        self._over = True
        self._timer.stop()
        log.info("closed: %s %r, painted=%s", self.n.kind, self.n.title, self._painted)
        self.hide()
        self.finished.emit()
        self.close()
