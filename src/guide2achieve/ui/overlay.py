"""Trophy notification, Platinum banner and display queue."""

from __future__ import annotations

import logging
import sys
from collections import deque

from PySide6.QtCore import (
    QEasingCurve, QEvent, QObject, QPoint, QPropertyAnimation, QRectF, Qt, QTimer, Signal,
)
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontMetrics, QGuiApplication, QLinearGradient, QPainter,
    QPainterPath, QPen, QPixmap, QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from guide2achieve import strings
from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.trophies import trophy_pixmap

log = logging.getLogger(__name__)

MARGIN = 24
TIER_GRADIENT = {
    Tier.BRONZE: ("#d39a5c", "#7a4a20"),
    Tier.SILVER: ("#f0f2f6", "#8d96a3"),
    Tier.GOLD: ("#ffe28a", "#c99a1c"),
    Tier.PLATINUM: ("#eef3ff", "#7f95d6"),
}


def _gradient(tier: Tier, rect: QRectF) -> QLinearGradient:
    a, b = TIER_GRADIENT[tier]
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0, QColor(a))
    g.setColorAt(1, QColor(b))
    return g


def _font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


class _Overlay(QWidget):
    """Frameless, translucent, always-on-top, focusless, click-through window."""

    finished = Signal()

    def __init__(self, n: TrophyNotification, w: int, h: int, duration_ms: int) -> None:
        flags = (Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                 | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        if sys.platform.startswith("linux") and QGuiApplication.platformName() == "xcb":
            flags |= Qt.X11BypassWindowManagerHint
        super().__init__(None, flags)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.n = n
        self.duration_ms = duration_ms
        self.setFixedSize(w, h)
        self._anim: QPropertyAnimation | None = None
        self._painted = False

    def event(self, e: QEvent) -> bool:
        if e.type() == QEvent.Type.Paint:
            self._painted = True
        return super().event(e)

    def _geo(self):
        screen = QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def target_pos(self) -> QPoint:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def _anim_ms(self) -> int:
        return max(1, min(250, self.duration_ms // 4))

    def start(self) -> None:
        self._enter()
        self.show()
        pos, screen = self.target_pos(), QGuiApplication.primaryScreen()
        log.info("shown: %s %r at %d,%d (%dx%d), screen %s", self.n.kind, self.n.title, pos.x(), pos.y(),
                 self.width(), self.height(), screen.name())
        QTimer.singleShot(max(0, self.duration_ms - self._anim_ms()), self._leave)

    def _enter(self) -> None:
        self.move(self.target_pos())

    def _leave(self) -> None:
        self._done()

    def _done(self) -> None:
        log.info("closed: %s %r, painted=%s", self.n.kind, self.n.title, self._painted)
        self.hide()
        self.finished.emit()
        self.close()


class TrophyToast(_Overlay):
    def __init__(self, n: TrophyNotification, duration_ms: int = 5000) -> None:
        super().__init__(n, 380, 108 if n.description else 88, duration_ms)
        self._icon = QPixmap(str(n.icon_path)) if n.icon_path else QPixmap()

    def target_pos(self) -> QPoint:
        g = self._geo()
        return QPoint(g.right() + 1 - MARGIN - self.width(), g.top() + MARGIN)

    def _offscreen(self) -> QPoint:
        g = self._geo()
        return QPoint(g.right() + 1, g.top() + MARGIN)

    def _slide(self, start: QPoint, end: QPoint, curve, on_done=None) -> None:
        self._anim = QPropertyAnimation(self, b"pos", self)
        self._anim.setDuration(self._anim_ms())
        self._anim.setStartValue(start)
        self._anim.setEndValue(end)
        self._anim.setEasingCurve(curve)
        if on_done:
            self._anim.finished.connect(on_done)
        self._anim.start()

    def _enter(self) -> None:
        self.move(self._offscreen())
        self._slide(self._offscreen(), self.target_pos(), QEasingCurve.OutCubic)

    def _leave(self) -> None:
        self._slide(self.pos(), self._offscreen(), QEasingCurve.InCubic, self._done)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(28, 30, 36, 235))
        p.drawRoundedRect(r, 12, 12)

        icon = QRectF(16, (self.height() - 56) / 2, 56, 56)
        clip = QPainterPath()
        clip.addRoundedRect(icon, 8, 8)
        p.save()
        p.setClipPath(clip)
        if not self._icon.isNull():
            p.drawPixmap(icon.toRect(), self._icon)
        else:
            p.fillRect(icon, QBrush(_gradient(self.n.tier, icon)))
        p.restore()

        badge = QRectF(icon.right() - 16, icon.bottom() - 16, 26, 26)
        p.setPen(QPen(QColor(28, 30, 36), 2))
        p.setBrush(QColor(44, 47, 56))
        p.drawEllipse(badge)
        p.drawPixmap(badge.adjusted(3, 3, -3, -3).toRect(), trophy_pixmap(self.n.tier, 40))

        x = icon.right() + 14
        width = self.width() - x - 16
        p.setPen(QColor(255, 255, 255, 153))
        p.setFont(_font(11))
        p.drawText(QRectF(x, 18, width, 16), Qt.AlignLeft | Qt.AlignVCenter, self.n.headline)
        p.setPen(QColor(238, 240, 246))
        title_font = _font(15, QFont.DemiBold)
        p.setFont(title_font)
        title = QFontMetrics(title_font).elidedText(self.n.title, Qt.ElideRight, int(width))
        p.drawText(QRectF(x, 34, width, 22), Qt.AlignLeft | Qt.AlignVCenter, title)
        y = 56
        if self.n.description:
            desc_font = _font(12)
            p.setPen(QColor(238, 240, 246, 215))
            p.setFont(desc_font)
            desc = QFontMetrics(desc_font).elidedText(self.n.description, Qt.ElideRight, int(width))
            p.drawText(QRectF(x, y, width, 18), Qt.AlignLeft | Qt.AlignVCenter, desc)
            y += 20
        p.setPen(QColor(255, 255, 255, 153))
        p.setFont(_font(11))
        p.drawText(QRectF(x, y, width, 16), Qt.AlignLeft | Qt.AlignVCenter, self.n.detail)
        p.end()


class PlatinumBanner(_Overlay):
    def __init__(self, n: TrophyNotification, duration_ms: int = 7000) -> None:
        super().__init__(n, 460, 200, duration_ms)

    def target_pos(self) -> QPoint:
        c = self._geo().center()
        return QPoint(c.x() - self.width() // 2, c.y() - self.height() // 2)

    def _fade(self, start: float, end: float, on_done=None) -> None:
        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.setDuration(self._anim_ms() * 2)
        self._anim.setStartValue(start)
        self._anim.setEndValue(end)
        if on_done:
            self._anim.finished.connect(on_done)
        self._anim.start()

    def _enter(self) -> None:
        self.move(self.target_pos())
        self.setWindowOpacity(0.0)
        self._fade(0.0, 1.0)

    def _leave(self) -> None:
        self._fade(self.windowOpacity(), 0.0, self._done)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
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
        title = _font(20, QFont.Bold)
        title.setLetterSpacing(QFont.PercentageSpacing, 112)
        p.setFont(title)
        p.drawText(QRectF(0, 80, self.width(), 28), Qt.AlignCenter, self.n.title)
        p.setFont(_font(14, QFont.DemiBold))
        p.drawText(QRectF(16, 110, self.width() - 32, 22), Qt.AlignCenter, self.n.headline)
        p.setPen(QColor(255, 255, 255, 170))
        p.setFont(_font(11))
        p.drawText(QRectF(24, 136, self.width() - 48, 44), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap,
                   self.n.detail)
        p.end()


class NotificationQueue(QObject):
    def __init__(self, sound=None, toast_ms: int = 5000, platinum_ms: int = 7000) -> None:
        super().__init__()
        self._sound = sound
        self._toast_ms = toast_ms
        self._platinum_ms = platinum_ms
        self._items: deque[TrophyNotification] = deque()
        self.current: _Overlay | None = None

    def enqueue(self, n: TrophyNotification) -> None:
        self._items.append(n)
        if self.current is None:
            self._next()

    def pending(self) -> int:
        return len(self._items)

    def _next(self) -> None:
        if not self._items:
            self.current = None
            return
        n = self._items.popleft()
        if n.kind == "platinum":
            w: _Overlay = PlatinumBanner(n, self._platinum_ms)
        else:
            w = TrophyToast(n, self._toast_ms)
        self.current = w
        w.finished.connect(self._on_finished)
        if self._sound is not None:
            self._sound.play(n.tier.value)
        w.start()

    def _on_finished(self) -> None:
        self.current = None
        QTimer.singleShot(150, self._next)


def _demo() -> None:  # manual visual check
    from PySide6.QtWidgets import QApplication

    from guide2achieve.ui.sound import SoundPlayer, assets_dir

    app = QApplication.instance() or QApplication([])
    q = NotificationQueue(SoundPlayer(assets_dir() / "sounds"))
    q.enqueue(TrophyNotification("trophy", strings.DEMO_TROPHY_TITLE, strings.TROPHY_HEADLINE,
                                 strings.DEMO_TROPHY_DETAIL, Tier.GOLD, None, strings.DEMO_TROPHY_DESC))
    q.enqueue(TrophyNotification("trophy", strings.DEMO_TROPHY_TITLE, strings.TROPHY_HEADLINE,
                                 strings.TIER_LABELS["BRONZE"], Tier.BRONZE, None))
    q.enqueue(TrophyNotification("platinum", strings.PLATINUM_TITLE, strings.DEMO_PLATINUM_GAME,
                                 strings.DEMO_PLATINUM_DETAIL, Tier.PLATINUM, None))
    QTimer.singleShot(5000 * 2 + 7000 + 1500, app.quit)
    app.exec()
