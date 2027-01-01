"""The Platinum: its own scene in the middle of the screen, which stays until the player closes it."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap, QRadialGradient

from guide2achieve import strings
from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import PLATINUM_CALM, PLATINUM_CLOSE, PLATINUM_FLASH, platinum_state, ramp
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.click_area import ClickArea
from guide2achieve.ui.effects import paint_flash, paint_motes, paint_pixmap, paint_rays, paint_shards, paint_sparks
from guide2achieve.ui.hold_close import HoldToClose
from guide2achieve.ui.overlay_base import FRAME_MS, Overlay, font
from guide2achieve.ui.trophies import trophy_pixmap

W, H = 760, 600
TROPHY = 160
CENTER = QPointF(W / 2, 240)
TEXT_W = 640
CALM_MS = 33  # half the frames while nothing but light moves
LIGHT = QColor("#b9cbff")


class PlatinumScene(Overlay):
    closing = Signal()  # the farewell begins

    def __init__(self, n: TrophyNotification, speed: float = 1.0, gamepad=None, keyboard: bool = True,
                 fallback_s: float = 30.0) -> None:
        geo = self._screen()
        self._k = min(1.0, geo.width() / W, geo.height() / H)
        super().__init__(n, round(W * self._k), round(H * self._k), speed)
        self.hit = PLATINUM_FLASH
        self.gamepad = gamepad
        self.click_area: ClickArea | None = None
        self._fallback = fallback_s
        self._left: float | None = None  # when the farewell began
        self._ring = 0.0
        self._fonts = (font(34, QFont.Bold), font(20, QFont.DemiBold), font(14))
        self._fonts[0].setLetterSpacing(QFont.PercentageSpacing, 118)
        self._hint_font = font(12)
        self.headline = QFontMetrics(self._fonts[1]).elidedText(n.headline, Qt.ElideRight, TEXT_W)
        self._detail = QFontMetrics(self._fonts[2]).elidedText(n.detail, Qt.ElideRight, TEXT_W)
        self._hint_w = QFontMetrics(self._hint_font).horizontalAdvance(strings.PLATINUM_CLOSE_HINT) + 58
        self._trophy = trophy_pixmap(n.tier, TROPHY * 2)
        self._shade = self._render_shade()
        self.holding = HoldToClose(keyboard=keyboard)
        self.holding.progress.connect(self._on_ring)
        self.holding.completed.connect(self.request_close)

    @staticmethod
    def _screen():
        from PySide6.QtGui import QGuiApplication

        return QGuiApplication.primaryScreen().availableGeometry()

    def _render_shade(self) -> QPixmap:
        """A darkness with no border, so the words read over any game."""
        pm = QPixmap(W, H)
        pm.fill(Qt.transparent)
        g = QRadialGradient(QPointF(0, 0), 1)
        for stop, alpha in ((0, 0.8), (0.35, 0.72), (0.6, 0.42), (0.82, 0.12), (1, 0)):
            g.setColorAt(stop, QColor(7, 9, 22, round(255 * alpha)))
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.translate(W / 2, H / 2)
        p.scale(W / 2, H / 2)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), 1, 1)
        p.end()
        return pm

    def target_pos(self) -> QPoint:
        c = self._geo().center()
        return QPoint(c.x() - self.width() // 2, c.y() - self.height() // 2)

    # ---- closing
    def accept_clicks(self) -> None:
        self.click_area = ClickArea()
        self.click_area.clicked.connect(self.request_close)

    def start(self) -> None:
        self.holding.start(self.gamepad.raw if self.gamepad is not None else None)
        super().start()

    def request_close(self) -> None:
        if self._left is not None:
            return
        self._left = self.t
        self.holding.stop()
        self.closing.emit()

    def _reachable(self) -> bool:
        return self.holding.keyboard_ok or (self.gamepad is not None and bool(self.gamepad.active_devices()))

    def _tick(self) -> None:
        super()._tick()
        if self._over:
            return
        if self._left is not None:
            if self.t >= self._left + PLATINUM_CLOSE:
                self._done()
        elif self.t >= self._fallback and not self._reachable():  # never stuck on the screen
            self.request_close()

    def _on_ring(self, k: float) -> None:
        self._ring = k
        self.update()

    def seek(self, t: float) -> None:
        super().seek(t)
        calm = t > PLATINUM_CALM + 1 and self._left is None
        self._timer.setInterval(CALM_MS if calm else FRAME_MS)
        if self.click_area is not None and self._clock.isValid():
            ready = t > PLATINUM_CALM and self._left is None
            if ready and not self.click_area.isVisible():
                self.click_area.setGeometry(self.hint_rect().toRect().translated(self.pos()))
                self.click_area.show()
                self.click_area.raise_()
            elif not ready:
                self.click_area.hide()

    def to_top(self) -> None:
        super().to_top()
        if self.click_area is not None and self.click_area.isVisible():
            self.click_area.raise_()

    def _done(self) -> None:
        self.holding.stop()
        if self.click_area is not None:
            self.click_area.close()
            self.click_area.deleteLater()
            self.click_area = None
        super()._done()

    # ---- painting
    def _scaled(self, r: QRectF) -> QRectF:
        return QRectF(r.x() * self._k, r.y() * self._k, r.width() * self._k, r.height() * self._k)

    def _lines(self) -> list[QRectF]:
        x = (W - TEXT_W) / 2
        return [QRectF(x, 342, TEXT_W, 46), QRectF(x, 392, TEXT_W, 28), QRectF(x, 424, TEXT_W, 22)]

    def _hint(self) -> QRectF:
        return QRectF((W - self._hint_w) / 2, 466, self._hint_w, 36)

    def text_rects(self) -> list[QRectF]:
        return [self._scaled(r) for r in self._lines()]

    def hint_rect(self) -> QRectF:
        return self._scaled(self._hint())

    def paintEvent(self, _event) -> None:
        t, s = self.t, platinum_state(self.t)
        bye = 0.0 if self._left is None else ramp(t, self._left, self._left + PLATINUM_CLOSE)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self._k, self._k)
        p.setOpacity(1 - bye ** 2)
        p.save()
        p.setOpacity(p.opacity() * ramp(t, 0, 0.6))
        p.drawPixmap(0, 0, self._shade)
        p.restore()
        paint_shards(p, CENTER, 290, LIGHT, s.shards, seed=11)
        paint_rays(p, CENTER, 238, LIGHT, s.rays * (0.75 + 0.5 * s.pulse), 9 * t)
        paint_flash(p, CENTER, 130, LIGHT, 0.3 * s.trophy + 0.25 * s.pulse + 0.5 * bye)
        paint_flash(p, CENTER, 145 + 75 * s.flash, LIGHT, s.flash)
        paint_sparks(p, CENTER, LIGHT, s.sparks, seed=5, count=54, reach=225)
        paint_motes(p, CENTER, 170, LIGHT, t, s.hint * (1 - bye), seed=3)
        size = TROPHY * s.scale * (1 + 0.05 * s.pulse + 0.12 * bye) / 2
        paint_pixmap(p, QRectF(CENTER.x() - size, CENTER.y() - size, 2 * size, 2 * size), self._trophy, s.trophy)
        words = zip(self._lines(), (self.n.title, self.headline, self._detail), self._fonts,
                    (QColor("#f4f7ff"), QColor("#dfe7ff"), QColor(255, 255, 255, 180)), s.lines)
        for rect, text, face, color, k in words:
            if k > 0:
                color.setAlphaF(color.alphaF() * k)
                p.setPen(color)
                p.setFont(face)
                p.drawText(rect.translated(0, 8 * (1 - k) ** 2), Qt.AlignCenter, text)
        if s.hint > 0 or self._ring > 0:
            self._paint_hint(p, max(s.hint, min(1.0, self._ring * 4)) * (1 - bye))
        p.end()

    def _paint_hint(self, p: QPainter, k: float) -> None:
        r = self._hint()
        p.save()
        p.setOpacity(p.opacity() * k)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 22))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        ring = QRectF(r.left() + 8, r.top() + 8, 20, 20)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 60), 2))
        p.drawEllipse(ring)
        if self._ring > 0:
            p.setPen(QPen(LIGHT, 2.6, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ring, 90 * 16, round(-360 * 16 * self._ring))
        x = ring.adjusted(6.5, 6.5, -6.5, -6.5)
        p.setPen(QPen(QColor(255, 255, 255, 215), 1.6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(x.topLeft(), x.bottomRight())
        p.drawLine(x.topRight(), x.bottomLeft())
        p.setPen(QColor(255, 255, 255, 190))
        p.setFont(self._hint_font)
        p.drawText(r.adjusted(38, 0, -12, 0), Qt.AlignVCenter | Qt.AlignLeft, strings.PLATINUM_CLOSE_HINT)
        p.restore()
