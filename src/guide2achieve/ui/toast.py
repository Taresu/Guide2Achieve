"""Bronze, Silver and Gold: the trophy appears, opens into a card with the achievement and closes again."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen, QPixmap

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import BEATS, SIZE, arrival, ease_out, edge_light, ramp, toast_state
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.click_area import ClickArea
from guide2achieve.ui.edge_light import EdgeLight
from guide2achieve.ui.effects import paint_ember, paint_flash, paint_glow, paint_pixmap, paint_sheen, paint_sparks, paint_turned
from guide2achieve.ui.overlay_base import Overlay, fit_scale, font, scaled
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.trophies import trophy_pixmap

GLOW = 24  # room for the light around the card; also its distance to the edges of the screen
BOX_H = 72
ROOM_BELOW = 60  # for the sparks of a big trophy; above and to the right is the edge of the screen
BOX_MIN, BOX_MAX = 240, 440
WINDOW_W, WINDOW_H = BOX_MAX + 2 * GLOW, BOX_H + 2 * GLOW + ROOM_BELOW
BIGGER = 1.4  # than the design, on a 1080p screen
EMBLEM = 56
PAD = (BOX_H - EMBLEM) // 2
TEXT_LEFT = PAD + EMBLEM + 14
TEXT_RIGHT = 18
MARK, MARK_GAP = 20, 6  # the small trophy beside the title
CLOSE, CLOSE_ZONE = 8, 34  # the x, and the corner that takes its clicks
BAR = 4
BAR_FILL = 0.7  # seconds
CROWDED = 5.0   # seconds a card stays open when others wait

LIGHT = {Tier.BRONZE: QColor("#e08a45"), Tier.SILVER: QColor("#cfd8e6"), Tier.GOLD: QColor("#ffc93c")}


class TrophyToast(Overlay):
    clicked = Signal()

    def __init__(self, n: TrophyNotification, speed: float = 1.0) -> None:
        geo = self._geo()
        self.scale = fit_scale(BIGGER, WINDOW_W, WINDOW_H, geo.width(), geo.height(), share=0.9)
        super().__init__(n, round(WINDOW_W * self.scale), round(WINDOW_H * self.scale), speed)
        self.length, self.hit = BEATS[n.tier].end, BEATS[n.tier].beat
        self.hold = (BEATS[n.tier].hit + CROWDED, BEATS[n.tier].close)
        self.light = EdgeLight(geo, LIGHT[n.tier], self.scale) if n.tier is Tier.GOLD else None
        self.click_area: ClickArea | None = None
        self.opens = False  # a click on the card opens the achievement
        self._icon = QPixmap(str(n.icon_path)) if n.icon_path else QPixmap()
        self._title_font, self._detail_font = font(15, QFont.DemiBold), font(11)
        title, detail = QFontMetrics(self._title_font), QFontMetrics(self._detail_font)
        wanted = TEXT_LEFT + max(MARK + MARK_GAP + title.horizontalAdvance(n.title) + CLOSE + 6,
                                 detail.horizontalAdvance(n.detail)) + 2 + TEXT_RIGHT
        self._box_w = max(BOX_MIN, min(BOX_MAX, wanted))
        room = self._box_w - TEXT_LEFT - TEXT_RIGHT
        self._title = title.elidedText(n.title, Qt.ElideRight, room - MARK - MARK_GAP - CLOSE - 6)
        self._detail = detail.elidedText(n.detail, Qt.ElideRight, room)
        self._mark = trophy_pixmap(n.tier, MARK * 3)

    def accept_clicks(self, opens: bool = True) -> None:
        self.opens = opens
        self.click_area = ClickArea()
        self.click_area.closed.connect(self.leave)
        self.click_area.clicked.connect(self._on_click)

    def leave(self) -> None:
        """Closes the card now, with its whole ending: the box shuts and the trophy says goodbye."""
        close = BEATS[self.n.tier].close
        if self.elapsed() + self._skipped < close:
            self._skipped = close - self.elapsed()
            self.seek(close)

    def _on_click(self) -> None:
        self.clicked.emit()
        self._done()  # at once: the details open in its place

    def target_pos(self) -> QPoint:
        g = self._geo()
        return QPoint(g.right() + 1 - self.width(), g.top())

    def to_top(self) -> None:
        for w in (self.light, self, self.click_area):  # the light behind, the clicks in front
            if w is not None and w.isVisible():
                w.raise_()

    def seek(self, t: float) -> None:
        super().seek(t)
        if self.light is not None and self._clock.isValid():
            self.light.set_strength(edge_light(self.n.tier, t))
        if self.click_area is not None and self._clock.isValid():
            beat = BEATS[self.n.tier]
            opened = beat.hit <= t < beat.close
            if opened and not self.click_area.isVisible():
                corner = self.close_zone().toRect()
                area = self.box_rect().toRect() if self.opens else corner
                self.click_area.setGeometry(area.translated(self.pos()))
                self.click_area.close_zone = corner.translated(-area.topLeft())
                self.click_area.show()
                self.click_area.raise_()
            elif not opened:
                self.click_area.hide()

    def _done(self) -> None:
        if self.light is not None:
            self.light.close()
            self.light.deleteLater()
            self.light = None
        if self.click_area is not None:
            self.click_area.close()
            self.click_area.deleteLater()
            self.click_area = None
        super()._done()

    # ---- where things go: on the design, then on the window
    def _box(self) -> QRectF:
        w = BOX_H + (self._box_w - BOX_H) * toast_state(self.n.tier, self.t).box
        return QRectF(WINDOW_W - GLOW - w, GLOW, w, BOX_H)

    def _texts(self) -> list[QRectF]:
        x, w = WINDOW_W - GLOW - self._box_w + TEXT_LEFT, self._box_w - TEXT_LEFT - TEXT_RIGHT
        indent = MARK + MARK_GAP
        top = GLOW + (16 if self.n.percent is None else 11)
        return [QRectF(x + indent, top, w - indent - CLOSE - 6, 22), QRectF(x, top + 23, w, 16)]

    def _x(self) -> QRectF:
        return QRectF(WINDOW_W - GLOW - CLOSE - 12, GLOW + 12, CLOSE, CLOSE)

    def _bar(self) -> QRectF | None:
        """How many players have it; none when nobody knows."""
        if self.n.percent is None:
            return None
        detail = self._texts()[1]
        return QRectF(detail.left(), detail.bottom() + 4, detail.width(), BAR)

    def _small_trophy(self) -> QRectF:
        title = self._texts()[0]
        return QRectF(title.left() - MARK_GAP - MARK, title.center().y() - MARK / 2, MARK, MARK)

    def box_rect(self) -> QRectF:
        return scaled(self._box(), self.scale)

    def text_rects(self) -> list[QRectF]:
        return [scaled(r, self.scale) for r in self._texts()]

    def close_zone(self) -> QRectF:
        return scaled(QRectF(WINDOW_W - GLOW - CLOSE_ZONE, GLOW, CLOSE_ZONE, CLOSE_ZONE), self.scale)

    def close_mark(self) -> QRectF:
        return scaled(self._x(), self.scale)

    def bar_rect(self) -> QRectF | None:
        bar = self._bar()
        return scaled(bar, self.scale) if bar is not None else None

    def mark_rect(self) -> QRectF:
        return scaled(self._small_trophy(), self.scale)

    def paintEvent(self, _event) -> None:
        s, box, light = toast_state(self.n.tier, self.t), self._box(), LIGHT[self.n.tier]
        emblem = QRectF(box.left() + PAD, box.top() + PAD, EMBLEM, EMBLEM)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.scale, self.scale)
        solid = min(1.0, s.box * 5)  # alone, the trophy floats with no card behind it
        paint_glow(p, box, light, s.glow * solid * (1 + 0.9 * s.impact))
        paint_flash(p, emblem.center(), EMBLEM, light, 0.35 * s.glow * (1 - solid))
        if solid > 0:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(20, 21, 26, round(242 * solid)))
            p.drawRoundedRect(box, 12, 12)
        self._paint_entrance(p, emblem, light)
        come = arrival(self.n.tier, self.t)
        grow = EMBLEM * (0.09 * s.impact + (come.scale - 1) / 2)
        self._paint_emblem(p, emblem.adjusted(-grow, -grow, grow, grow), s.trophy, s.icon, come.turn)
        self._paint_polish(p, emblem)
        if s.text > 0:
            p.setClipRect(box)
            title, detail = self._texts()
            p.setPen(QColor(244, 245, 250, round(255 * s.text)))
            p.setFont(self._title_font)
            p.drawText(title, Qt.AlignLeft | Qt.AlignVCenter, self._title)
            paint_pixmap(p, self._small_trophy(), self._mark, s.text)
            tint = QColor(light) if self.n.percent is None else rarity_color(self.n.percent)
            tint.setAlphaF(0.9 * s.text)
            p.setPen(tint)
            p.setFont(self._detail_font)
            p.drawText(detail, Qt.AlignLeft | Qt.AlignVCenter, self._detail)
            self._paint_bar(p, s.text)
            if self.click_area is not None:
                x = self._x()
                p.setPen(QPen(QColor(244, 245, 250, round(170 * s.text)), 1.6, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(x.topLeft(), x.bottomRight())
                p.drawLine(x.topRight(), x.bottomLeft())
        p.end()

    def _paint_bar(self, p: QPainter, opacity: float) -> None:
        bar = self._bar()
        if bar is None:
            return
        opened = BEATS[self.n.tier].hit
        share = min(100.0, max(0.0, self.n.percent)) / 100 * ease_out(ramp(self.t, opened, opened + BAR_FILL))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, round(34 * opacity)))
        p.drawRoundedRect(bar, BAR / 2, BAR / 2)
        color = rarity_color(self.n.percent)
        color.setAlphaF(opacity)
        p.setBrush(color)
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), max(BAR, bar.width() * share), BAR), BAR / 2, BAR / 2)

    def _paint_emblem(self, p: QPainter, rect: QRectF, trophy: float, icon: float, turn: float) -> None:
        if self._icon.isNull():
            trophy, icon = trophy + icon, 0.0  # nothing to change to: the trophy stays
        size = round(EMBLEM * 2 * SIZE.get(self.n.tier, 1.0))
        paint_turned(p, rect, trophy_pixmap(self.n.tier, size), turn, trophy)
        if icon > 0:
            clip = QPainterPath()
            clip.addRoundedRect(rect, 8, 8)
            p.save()
            p.setClipPath(clip)
            paint_pixmap(p, rect, self._icon, icon)
            p.restore()

    def _paint_entrance(self, p: QPainter, emblem: QRectF, light: QColor) -> None:
        """Light behind the trophy. Silver has its own on the metal, so it's painted after it."""
        center, opens = emblem.center(), BEATS[self.n.tier].open
        if self.n.tier is Tier.BRONZE:
            paint_ember(p, center, 54, light, ramp(self.t, 0, opens))
        elif self.n.tier is Tier.GOLD:
            beat = BEATS[self.n.tier].beat
            paint_flash(p, center, 84, light, ramp(self.t, beat, beat + 0.04) * (1 - ramp(self.t, beat + 0.04, beat + 0.5)))
            paint_sparks(p, center, light, ramp(self.t, beat, opens), seed=7, count=34, reach=104)

    def _paint_polish(self, p: QPainter, emblem: QRectF) -> None:
        if self.n.tier is Tier.SILVER:
            paint_sheen(p, emblem, trophy_pixmap(Tier.SILVER, EMBLEM * 2), ramp(self.t, 0.1, BEATS[Tier.SILVER].open))
