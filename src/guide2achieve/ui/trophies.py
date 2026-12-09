"""Ícones de troféu por tipo, gerados pelo projeto."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from guide2achieve.core.tiers import Tier

_DIR = Path(__file__).resolve().parent.parent / "assets" / "trophies"
_FILES = {Tier.GOLD: "source_gold.png", Tier.SILVER: "silver.png",
          Tier.BRONZE: "bronze.png", Tier.PLATINUM: "platinum.png"}


def trophy_path(tier: Tier) -> Path:
    return _DIR / _FILES[tier]


@lru_cache(maxsize=64)
def trophy_pixmap(tier: Tier, size: int) -> QPixmap:
    path = trophy_path(tier)
    if size <= 48:
        path = path.with_name(path.stem + "_small.png")
    pm = QPixmap(str(path))
    return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
