"""Invisible window over the open card: the only part of a notification that takes clicks."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from guide2achieve.ui.overlay_base import make_click_through


class ClickArea(QWidget):
    clicked = Signal()

    def __init__(self) -> None:
        super().__init__(None)
        make_click_through(self)
        self.setWindowFlag(Qt.WindowTransparentForInput, False)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))  # Windows sends clicks on fully clear pixels to what is behind
        p.end()
