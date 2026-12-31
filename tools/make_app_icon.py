"""Generates assets/app.png (Linux menu) and assets/app.ico (Windows Start menu) from the gold trophy."""

from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter

ASSETS = Path(__file__).parents[1] / "src/guide2achieve/assets"
SIZES = (16, 24, 32, 48, 64, 256)


def png(source: QImage, size: int) -> bytes:
    canvas = QImage(size, size, QImage.Format_ARGB32)
    canvas.fill(Qt.transparent)
    image = source.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p = QPainter(canvas)
    p.drawImage((size - image.width()) // 2, (size - image.height()) // 2, image)
    p.end()
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    canvas.save(buffer, "PNG")
    return bytes(buffer.data())


def main() -> None:
    _app = QGuiApplication([])
    source = QImage(str(ASSETS / "trophies/source_gold.png"))
    images = [png(source, s) for s in SIZES]
    (ASSETS / "app.png").write_bytes(images[-1])
    offset = 6 + 16 * len(SIZES)
    entries = b""
    for size, data in zip(SIZES, images):
        entries += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    (ASSETS / "app.ico").write_bytes(struct.pack("<HHH", 0, 1, len(SIZES)) + entries + b"".join(images))


if __name__ == "__main__":
    main()
