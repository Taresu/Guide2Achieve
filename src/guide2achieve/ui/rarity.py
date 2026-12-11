"""Rarity filter options and their representative colors."""

from PySide6.QtGui import QIcon, QPixmap

from guide2achieve import strings
from guide2achieve.core.tiers import RarityBand
from guide2achieve.ui.text_paint import rarity_color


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
