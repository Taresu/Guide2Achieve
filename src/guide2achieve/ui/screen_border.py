"""Square frame of light around the screen, in the trophy's color.

A solid line on the edge with a short glow, and a thin line floating inside it that drifts and jumps
with the impacts. Four narrow windows, one per side: nothing covers the middle of the game.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QWidget

from guide2achieve.core.reveal import sway
from guide2achieve.ui.overlay_base import make_click_through

DEPTH = 64
LINE = 4    # thickness of the line on the edge
PACE = 0.03  # seconds between repaints: this light doesn't need every frame, the card does
FADE = ((0.0, 0.55), (0.2, 0.3), (0.5, 0.1), (1.0, 0.0))  # distance from the edge → light


def inset(t: float, push: float) -> float:
    """Distance from the edge of the screen to the inner line."""
    return 15 + 2.5 * sway(t)[0] + 34 * push


class _Strip(QWidget):
    def __init__(self, area: QRect, screen: QRect, color: QColor) -> None:
        super().__init__(None)
        make_click_through(self)
        self.setGeometry(area)
        self._area = area
        self._screen = QRectF(screen)
        self._color = color
        self.strength = 0.0
        self.inset = 0.0
        self._glow = self._render()

    def _render(self) -> QPixmap:
        pm = QPixmap(self._area.size())
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.translate(-self._area.topLeft())
        s = self._screen
        inner = s.adjusted(DEPTH, DEPTH, -DEPTH, -DEPTH)
        corners = (s.topLeft(), s.topRight(), s.bottomRight(), s.bottomLeft())
        inside = (inner.topLeft(), inner.topRight(), inner.bottomRight(), inner.bottomLeft())
        p.setPen(Qt.NoPen)
        for i, inward in enumerate((QPointF(0, 1), QPointF(-1, 0), QPointF(0, -1), QPointF(1, 0))):
            j = (i + 1) % 4
            g = QLinearGradient(corners[i], corners[i] + inward * DEPTH)
            for stop, alpha in FADE:
                c = QColor(self._color)
                c.setAlphaF(alpha)
                g.setColorAt(stop, c)
            p.setBrush(g)
            p.drawPolygon(QPolygonF([corners[i], corners[j], inside[j], inside[i]]))  # mitred: square corners
        p.end()
        return pm

    def paintEvent(self, _event) -> None:
        if self.strength <= 0:
            return
        p = QPainter(self)
        p.setOpacity(self.strength)
        p.drawPixmap(0, 0, self._glow)
        p.translate(-self._area.topLeft())
        p.setPen(QPen(self._color, LINE, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        half = LINE / 2
        p.drawRect(self._screen.adjusted(half, half, -half, -half))
        p.setPen(QPen(self._color.lighter(125), 1.5, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.setOpacity(self.strength * 0.8)
        d = self.inset
        p.drawRect(self._screen.adjusted(d, d, -d, -d))
        p.end()


class ScreenBorder:
    def __init__(self, screen: QRect, color: QColor) -> None:
        self._last = -1.0
        x, y, w, h = screen.getRect()
        areas = (QRect(x, y, w, DEPTH), QRect(x, y + h - DEPTH, w, DEPTH),
                 QRect(x, y + DEPTH, DEPTH, h - 2 * DEPTH), QRect(x + w - DEPTH, y + DEPTH, DEPTH, h - 2 * DEPTH))
        self.strips = [_Strip(a, screen, color) for a in areas]

    def show(self) -> None:
        for s in self.strips:
            s.show()

    def seek(self, strength: float, t: float, push: float) -> None:
        if strength <= 0 and all(s.strength <= 0 for s in self.strips):
            return
        if strength > 0 and 0 <= t - self._last < PACE:
            return
        self._last = t
        for s in self.strips:
            s.strength, s.inset = strength, inset(t, push)
            s.update()

    def close(self) -> None:
        for s in self.strips:
            s.close()
            s.deleteLater()
        self.strips = []
