"""Invisible window over the open card: the only part of a notification that takes clicks."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from guide2achieve.ui.overlay_base import make_click_through


class ClickArea(QWidget):
    clicked = Signal()
    closed = Signal()  # the click was on the x

    def __init__(self) -> None:
        super().__init__(None)
        self.close_zone = QRect()
        make_click_through(self)
        self.setWindowFlag(Qt.WindowTransparentForInput, False)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            (self.closed if self.close_zone.contains(e.position().toPoint()) else self.clicked).emit()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))  # Windows sends clicks on fully clear pixels to what is behind
        p.end()
