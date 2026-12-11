"""Text with bold parts in painted rows: the amount in a description and the `?` of an unknown counter."""

import math
from html import escape

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen

from guide2achieve.core.progress import highlight_parts

Parts = list[tuple[str, bool]]


def counter_parts(text: str) -> Parts:
    """`?/300` → the `?` stands out; a known count is drawn as is."""
    if not text:
        return []
    if text.startswith("?"):
        return [("?", True), (text[1:], False)]
    return [(text, False)]


def desc_html(text: str) -> str:
    """Rich text for a QLabel: the description with its amount in bold."""
    return "".join(f"<b>{escape(t, quote=False)}</b>" if bold else escape(t, quote=False)
                   for t, bold in highlight_parts(text))


def layout_parts(parts: Parts, font: QFont, bold: QFont, width: int) -> list[tuple[str, bool, int]]:
    """(text, bold, x) of each part, cut with "…" where the parts no longer fit in `width`."""
    out: list[tuple[str, bool, int]] = []
    x = 0
    for i, (text, is_bold) in enumerate(parts):
        fm = QFontMetrics(bold if is_bold else font)
        w = fm.horizontalAdvance(text)
        last = i == len(parts) - 1
        if x + w <= width and (last or x + w < width):
            out.append((text, is_bold, x))
            x += w
            continue
        cut = fm.elidedText(text, Qt.ElideRight, max(0, width - x))
        if cut and cut != "…" or not out:
            out.append((cut or "…", is_bold, x))
        else:  # not even one letter fits: the ellipsis goes on the previous part
            prev, pb, px = out.pop()
            pfm = QFontMetrics(bold if pb else font)
            out.append((pfm.elidedText(prev + text, Qt.ElideRight, width - px), pb, px))
        break
    return out


def parts_width(parts: Parts, font: QFont, bold: QFont) -> int:
    return sum(QFontMetrics(bold if b else font).horizontalAdvance(t) for t, b in parts)


def draw_parts(p: QPainter, rect: QRect, parts: Parts, font: QFont, bold: QFont,
               align_right: bool = False) -> list[QRect]:
    """Draws the parts on one line, vertically centred; left-aligned ones are elided to the rect.

    Returns where each drawn part ended up (the `?` of a counter is clickable).
    """
    laid = layout_parts(parts, font, bold, rect.width())
    shift = rect.width() - parts_width([(t, b) for t, b, _ in laid], font, bold) if align_right else 0
    out = []
    for text, is_bold, x in laid:
        f = bold if is_bold else font
        p.setFont(f)
        left = rect.left() + shift + x
        p.drawText(QRect(left, rect.top(), rect.width(), rect.height()), Qt.AlignLeft | Qt.AlignVCenter, text)
        out.append(QRect(left, rect.top(), QFontMetrics(f).horizontalAdvance(text), rect.height()))
    return out


class MarkClicks:
    """Mixin for list views: a click on a counter's `?` shows the explanation in a balloon."""

    last_tip = ""

    def _marks(self) -> dict:
        if not hasattr(self, "_mark_rects"):
            self._mark_rects = {}
        return self._mark_rects

    def record_mark(self, row: int, counter: str, rects: list[QRect]) -> None:
        if counter.startswith("?") and rects:
            self._marks()[row] = rects[0].adjusted(-6, -4, 6, 4)  # a comfortable target around the glyph
        else:
            self._marks().pop(row, None)

    def mark_rect(self, row: int) -> QRect | None:
        return self._marks().get(row)

    def show_mark_tip(self, row: int, pos, tip: str, viewport) -> bool:
        rect = self._marks().get(row)
        if rect is None or not tip or not rect.contains(pos):
            return False
        from PySide6.QtWidgets import QToolTip

        QToolTip.showText(viewport.mapToGlobal(pos), tip, viewport)
        self.last_tip = tip
        return True


def bold_of(font: QFont, grow: int = 0) -> QFont:
    """The same font in bold, optionally a few pixels larger (the counter's `?`)."""
    b = QFont(font)
    b.setBold(True)
    if grow:
        b.setPixelSize(max(1, font.pixelSize()) + grow) if font.pixelSize() > 0 else b.setPointSize(
            font.pointSize() + grow)
    return b


def counter_fonts(px: int = 13) -> tuple[QFont, QFont]:
    """The counter (`37/100`, `/150`) and its `?`, two pixels larger and bold: the same look everywhere."""
    font = QFont()
    font.setPixelSize(px)
    font.setWeight(QFont.DemiBold)
    mark = QFont(font)
    mark.setPixelSize(px + 2)
    mark.setBold(True)
    return font, mark


def rarity_color(percent: float) -> QColor:
    """Red (almost nobody got it) → green (almost everyone), on a log scale: 1%, 10% and 50% look different."""
    pct = min(100.0, max(0.0, percent))
    t = math.log10(1 + pct) / math.log10(101)
    return QColor.fromHsl(round(120 * t), 170, 150)


SECRET_INK = QColor(170, 180, 205)


def draw_secret_frame(p: QPainter, rect: QRect) -> None:
    """Dashed outline around a concealed secret achievement."""
    p.save()
    pen = QPen(SECRET_INK, 1.4, Qt.CustomDashLine)
    pen.setDashPattern([5, 4])
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.setRenderHint(QPainter.Antialiasing)
    p.drawRoundedRect(QRectF(rect).adjusted(0.7, 0.7, -0.7, -0.7), 10, 10)
    p.restore()


def draw_secret_mark(p: QPainter, icon: QRect) -> None:
    """A large `?` over the icon of a concealed secret achievement."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(8, 12, 28, 150))
    p.drawRoundedRect(icon, 6, 6)
    f = QFont()
    f.setPixelSize(max(12, int(icon.height() * 0.62)))
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor(235, 238, 248))
    p.drawText(icon, Qt.AlignCenter, "?")
    p.restore()


def secret_font(font: QFont) -> QFont:
    """The concealed description: italic, so it never reads like a real one."""
    f = QFont(font)
    f.setItalic(True)
    return f
