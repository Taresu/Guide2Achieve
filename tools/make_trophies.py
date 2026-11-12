"""Gera as variantes de troféu (ouro, prata, bronze, platina) a partir do ícone dourado.

Recolore só o metal (matiz ~18-55°, claro); base azul-marinho e madeira ficam intactas.
Uso: QT_QPA_PLATFORM=offscreen uv run python tools/make_trophies.py
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QColor, QGuiApplication, QImage

DIR = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "trophies"
SIZE = 256


def is_metal(h: int, s: int, v: int) -> bool:
    return 18 <= h <= 55 and s >= 40 and v >= 140


def recolor(c: QColor, tier: str) -> QColor:
    h, s, v, a = c.getHsv()
    if tier == "silver":
        # o sombreado do ouro está na saturação: vira escurecimento no metal claro
        out = QColor.fromHsv(215, 22, max(0, min(255, int(v - s * 0.42 + 28))), a)
    elif tier == "bronze":
        out = QColor.fromHsv(22, min(255, int(s * 1.1)), int(v * 0.78), a)
    elif tier == "platinum":
        out = QColor.fromHsv(222, int(s * 0.45), max(0, min(255, int(v - s * 0.22 + 18))), a)
    else:
        out = c
    return out


def main() -> None:
    QGuiApplication([])
    src = QImage(str(DIR / "source_gold.png")).convertToFormat(QImage.Format_ARGB32)
    for tier in ("silver", "bronze", "platinum"):  # ouro = o próprio source_gold.png
        img = src.copy()
        if tier != "gold":
            for y in range(img.height()):
                for x in range(img.width()):
                    c = img.pixelColor(x, y)
                    if c.alpha() == 0:
                        continue
                    h, s, v, _ = c.getHsv()
                    if is_metal(h, s, v):
                        img.setPixelColor(x, y, recolor(c, tier))
        img.save(str(DIR / f"{tier}.png"))


if __name__ == "__main__":
    main()
