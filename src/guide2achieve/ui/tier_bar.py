"""Barra de progresso segmentada por tipo de troféu + legenda (spec §10).

Cada trecho tem largura proporcional ao total do tipo; a parte obtida usa o tom claro da
medalha e o restante o tom escuro. Platina apagada no fim, acesa a 100%.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QToolTip, QWidget

from guide2achieve import strings
from guide2achieve.core.panel_model import PanelStats, tier_segments
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.trophies import trophy_pixmap

# (claro início, claro fim, escuro) por tipo
TIER_COLORS = {
    Tier.BRONZE: ("#e0a46a", "#a8682f", "#4a3020"),
    Tier.SILVER: ("#eef1f6", "#a9b1bd", "#3c424b"),
    Tier.GOLD: ("#ffe28a", "#d9a520", "#4d3e12"),
    Tier.PLATINUM: ("#eef3ff", "#9fb4ff", "#2e3550"),
}
BAR_H = 8
GAP = 3
LEGEND_H = 20
TROPHY = 22


class TierBar(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setMouseTracking(True)
        self._stats: PanelStats | None = None
        self._segs: list[tuple[Tier, float, float]] = []
        self.mastered = False

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(400, BAR_H + 8 + LEGEND_H)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def set_stats(self, stats: PanelStats) -> None:
        self._stats = stats
        self._segs = tier_segments(stats)
        self.mastered = bool(stats.total) and stats.unlocked == stats.total
        self.setFixedHeight(BAR_H + 8 + LEGEND_H)
        self.update()

    def bar_width(self) -> float:
        return max(1.0, self.width() - TROPHY - 8)

    def _seg_rects(self) -> list[tuple[Tier, QRectF, float]]:
        n = len(self._segs)
        usable = self.bar_width() - GAP * max(0, n - 1)
        x, out = 0.0, []
        for tier, share, done in self._segs:
            w = max(4.0, usable * share)
            out.append((tier, QRectF(x, (TROPHY - BAR_H) / 2, w, BAR_H), done))
            x += w + GAP
        return out

    def tooltip_at(self, x: float) -> str:
        for tier, rect, _done in self._seg_rects():
            if rect.left() <= x <= rect.right() + GAP:
                got, total = self._stats.by_tier[tier]
                pct = got * 100 // total if total else 0
                return strings.BAR_TOOLTIP.format(tier=tier.label, got=got, total=total, pct=pct)
        return ""

    def legend(self) -> list[tuple[Tier, str]]:
        if self._stats is None:
            return []
        return [(t, f"{self._stats.by_tier[t][0]}/{self._stats.by_tier[t][1]}") for t, _s, _d in self._segs]

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        tip = self.tooltip_at(e.position().x())
        if tip:
            QToolTip.showText(e.globalPosition().toPoint(), tip, self)
        else:
            QToolTip.hideText()

    def paintEvent(self, _e) -> None:  # noqa: N802
        if self._stats is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for tier, rect, done in self._seg_rects():
            light_a, light_b, dark = TIER_COLORS[tier]
            clip = QPainterPath()
            clip.addRoundedRect(rect, BAR_H / 2, BAR_H / 2)
            p.save()
            p.setClipPath(clip)
            p.fillRect(rect, QColor(dark))
            if done > 0:
                fill = QRectF(rect.left(), rect.top(), rect.width() * done, rect.height())
                g = QLinearGradient(fill.topLeft(), fill.topRight())
                g.setColorAt(0, QColor(light_a))
                g.setColorAt(1, QColor(light_b))
                p.fillRect(fill, g)
            p.restore()
        # Platina no fim: apagada até 100%
        trophy_rect = QRectF(self.width() - TROPHY, 0, TROPHY, TROPHY)
        p.setOpacity(1.0 if self.mastered else 0.3)
        p.drawPixmap(trophy_rect.toRect(), trophy_pixmap(Tier.PLATINUM, TROPHY * 2))
        p.setOpacity(1.0)
        # legenda: troféu + obtidas/total
        f = QFont()
        f.setPixelSize(12)
        p.setFont(f)
        x, y = 0.0, TROPHY + 2
        for tier, text in self.legend():
            p.drawPixmap(QRectF(x, y, 16, 16).toRect(), trophy_pixmap(tier, 32))
            p.setPen(QColor(238, 240, 246, 200))
            p.drawText(QRectF(x + 20, y - 1, 80, 18), Qt.AlignLeft | Qt.AlignVCenter, text)
            x += 20 + p.fontMetrics().horizontalAdvance(text) + 16
        p.end()
