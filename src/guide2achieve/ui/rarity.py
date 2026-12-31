"""Rarity filter options and their representative colors."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QComboBox

from guide2achieve import strings
from guide2achieve.core.tiers import RarityBand
from guide2achieve.ui.text_paint import rarity_color


_STYLE = (
    "QComboBox { color: #eef0f6; background: #1a2340; border: 1px solid rgba(255,255,255,0.15);"
    " border-radius: 6px; padding: 6px 8px; }"
    "QComboBox::drop-down { border: none; background: transparent; width: 24px; }"
    "QComboBox QAbstractItemView { color: #eef0f6; background: #1a2340; selection-background-color: #34457a; }"
)


class RarityCombo(QComboBox):
    """Dark rarity filter that draws its own arrow.

    A styled combo either keeps the platform's frame around the arrow or, without it, loses the arrow.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet(_STYLE)

    def paintEvent(self, e) -> None:  # noqa: N802
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(238, 240, 246, 190), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 16, self.height() / 2
        p.drawPolyline(QPolygonF([QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)]))
        p.end()


def populate_rarity_filter(combo, rows=None) -> None:
    selected = combo.currentData()
    available = None if rows is None else {row.band.value if row.band else "unknown" for row in rows}
    blocked = combo.blockSignals(True)
    combo.clear()
    combo.addItem(strings.RARITY_ALL, "")
    for band in reversed(list(RarityBand)):
        if available is not None and band.value not in available:
            continue
        swatch = QPixmap(14, 14)
        swatch.fill(rarity_color(band.midpoint))
        combo.addItem(QIcon(swatch), band.filter_label, band.value)
    if available is None or "unknown" in available:
        combo.addItem(strings.RARITY_UNKNOWN, "unknown")
    index = combo.findData(selected)
    combo.setCurrentIndex(index if index >= 0 else 0)
    combo.blockSignals(blocked)
