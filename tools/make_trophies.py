"""Makes the trophy icons of the app from the large drawings.

Usage: uv run python tools/make_trophies.py FOLDER
FOLDER has bronze.png, silver.png, gold.png and platinum.png: square, transparent and framed alike.
Run tools/make_app_icon.py afterwards, as the app's icon is the gold trophy.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

DIR = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "trophies"
FILES = {"bronze": "bronze", "silver": "silver", "gold": "source_gold", "platinum": "platinum"}
SIZE, SMALL = 512, 128  # the Platinum scene and the README; lists and the tray


def shrink(image: QImage, size: int) -> QImage:
    """By halves, so that no pixel of the drawing is skipped."""
    image = image.convertToFormat(QImage.Format_ARGB32_Premultiplied)
    while image.width() >= 2 * size:
        image = image.scaled(image.width() // 2, image.height() // 2, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    if image.width() != size:
        image = image.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return image.convertToFormat(QImage.Format_ARGB32)


def main(folder: Path) -> None:
    for source, name in FILES.items():
        image = QImage(str(folder / f"{source}.png"))
        if image.isNull() or image.width() != image.height():
            raise SystemExit(f"{source}.png: a square picture is needed in {folder}")
        for suffix, size in (("", SIZE), ("_small", SMALL)):
            clean = QImage(shrink(image, size))
            for key in clean.textKeys():
                clean.setText(key, "")
            clean.save(str(DIR / f"{name}{suffix}.png"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
