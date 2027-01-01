"""Light on the right edge of the screen, in the trophy's color, when it leaves with a blow."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QWidget

from guide2achieve.ui.overlay_base import make_click_through

WIDTH = 260  # a narrow strip: cheap to repaint and away from the action
SPARE = 24   # drawn past the edges, so that a shake never uncovers them


class EdgeLight(QWidget):
    def __init__(self, screen: QRect, color: QColor) -> None:
        super().__init__(None)
        make_click_through(self)
        self.setGeometry(screen.right() + 1 - WIDTH, screen.top(), WIDTH, screen.height())
        self._strength, self._shift = 0.0, (0.0, 0.0)
        self._image = self._render(color)

    def _render(self, color: QColor) -> QPixmap:
        pm = QPixmap(self.width() + 2 * SPARE, self.height() + 2 * SPARE)
        pm.fill(Qt.transparent)
        g = QRadialGradient(QPointF(0, 0), 1)
        for stop, alpha in ((0, 0.62), (0.3, 0.3), (0.65, 0.08), (1, 0)):
            c = QColor(color)
            c.setAlphaF(alpha)
            g.setColorAt(stop, c)
        p = QPainter(pm)
        p.setPen(Qt.NoPen)
        p.translate(SPARE + WIDTH, SPARE + 60)  # level with the trophy
        p.scale(WIDTH, self.height() * 0.8)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), 1, 1)
        p.end()
        return pm

    def set_strength(self, k: float, shift: tuple[float, float] = (0.0, 0.0)) -> None:
        if (k, shift) == (self._strength, self._shift):
            return
        self._strength, self._shift = k, shift
        self.setVisible(k > 0)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setOpacity(self._strength)
        p.drawPixmap(QPointF(self._shift[0] - SPARE, self._shift[1] - SPARE), self._image)
        p.end()
