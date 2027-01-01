"""Light on the right edge of the screen, in the trophy's color, when it lands."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

from guide2achieve.ui.overlay_base import make_click_through

WIDTH = 260  # a narrow strip: cheap to repaint and away from the action


class EdgeLight(QWidget):
    def __init__(self, screen: QRect, color: QColor, scale: float = 1.0) -> None:
        super().__init__(None)
        make_click_through(self)
        self._scale = scale  # of the card beside it
        width = round(WIDTH * scale)
        self.setGeometry(screen.right() + 1 - width, screen.top(), width, screen.height())
        self._strength = 0.0
        self._image = self._render(color)

    def _render(self, color: QColor) -> QPixmap:
        pm = QPixmap(self.size())
        pm.fill(Qt.transparent)
        g = QRadialGradient(QPointF(0, 0), 1)
        for stop, alpha in ((0, 0.62), (0.3, 0.3), (0.65, 0.08), (1, 0)):
            c = QColor(color)
            c.setAlphaF(alpha)
            g.setColorAt(stop, c)
        p = QPainter(pm)
        p.setPen(Qt.NoPen)
        p.translate(self.width(), 60 * self._scale)  # level with the trophy
        p.scale(self.width(), self.height() * 0.8)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), 1, 1)
        p.end()
        return pm

    def set_strength(self, k: float) -> None:
        if k == self._strength:
            return
        self._strength = k
        self.setVisible(k > 0)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setOpacity(self._strength)
        p.drawPixmap(0, 0, self._image)
        p.end()
