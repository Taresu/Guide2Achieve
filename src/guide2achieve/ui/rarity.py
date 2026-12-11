"""Rarity filter options and their representative colors."""

from PySide6.QtGui import QIcon, QPixmap

from guide2achieve import strings
from guide2achieve.core.tiers import RarityBand
from guide2achieve.ui.text_paint import rarity_color


def populate_rarity_filter(combo) -> None:
    combo.addItem(strings.RARITY_ALL, "")
    for band in RarityBand:
        swatch = QPixmap(14, 14)
        swatch.fill(rarity_color(band.midpoint))
        combo.addItem(QIcon(swatch), band.filter_label, band.value)
    combo.addItem(strings.RARITY_UNKNOWN, "unknown")
