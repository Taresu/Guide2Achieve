"""Light all around the screen, in the trophy's color.

Four thin windows, one per side: nothing covers the middle of the game, and little is repainted.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from guide2achieve.ui.overlay_base import make_click_through

DEPTH = 110
FADE = ((0.0, 0.85), (0.06, 0.6), (0.25, 0.28), (0.6, 0.07), (1.0, 0.0))  # distance from the edge → light


class _Strip(QWidget):
    def __init__(self, area: QRect, screen: QRect, color: QColor) -> None:
        super().__init__(None)
        make_click_through(self)
        self.setGeometry(area)
        self.strength = 0.0
        self._image = self._render(area, screen, color)

    def _render(self, area: QRect, screen: QRect, color: QColor) -> QPixmap:
        pm = QPixmap(area.size())
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.translate(-area.topLeft())
        s = QRectF(screen)
        sides = ((s.topLeft(), QPointF(0, 1), QRectF(s.left(), s.top(), s.width(), DEPTH)),
                 (s.bottomLeft(), QPointF(0, -1), QRectF(s.left(), s.bottom() - DEPTH, s.width(), DEPTH)),
                 (s.topLeft(), QPointF(1, 0), QRectF(s.left(), s.top(), DEPTH, s.height())),
                 (s.topRight(), QPointF(-1, 0), QRectF(s.right() - DEPTH, s.top(), DEPTH, s.height())))
        for edge, inward, band in sides:  # each window paints its part of the whole frame, so corners match
            g = QLinearGradient(edge, edge + inward * DEPTH)
            for stop, alpha in FADE:
                c = QColor(color)
                c.setAlphaF(alpha)
                g.setColorAt(stop, c)
            p.fillRect(band, g)
        p.end()
        return pm

    def paintEvent(self, _event) -> None:
        if self.strength <= 0:
            return
        p = QPainter(self)
        p.setOpacity(self.strength)
        p.drawPixmap(0, 0, self._image)
        p.end()


class ScreenBorder:
    def __init__(self, screen: QRect, color: QColor) -> None:
        x, y, w, h = screen.getRect()
        areas = (QRect(x, y, w, DEPTH), QRect(x, y + h - DEPTH, w, DEPTH),
                 QRect(x, y + DEPTH, DEPTH, h - 2 * DEPTH), QRect(x + w - DEPTH, y + DEPTH, DEPTH, h - 2 * DEPTH))
        self.strips = [_Strip(a, screen, color) for a in areas]

    def show(self) -> None:
        for s in self.strips:
            s.show()

    def set_strength(self, k: float) -> None:
        for s in self.strips:
            if s.strength != k:
                s.strength = k
                s.update()

    def close(self) -> None:
        for s in self.strips:
            s.close()
            s.deleteLater()
        self.strips = []
