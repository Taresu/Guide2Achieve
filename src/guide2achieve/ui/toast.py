"""Bronze, Silver and Gold: the trophy appears, opens into a card with the achievement and closes again."""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPixmap

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import BEATS, POWER, SIZE, arrival, blast, border_light, charge, fire, push, ramp, sway, toast_state
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.effects import paint_blast, paint_ember, paint_fire, paint_flash, paint_glow, paint_pixmap, paint_sparks, paint_turned, sheen
from guide2achieve.ui.overlay_base import Overlay, font
from guide2achieve.ui.screen_border import ScreenBorder
from guide2achieve.ui.trophies import trophy_pixmap

GLOW = 24  # room for the light around the card; also its distance to the edges of the screen
TOP = 56   # the flames rise above the card
BOX_H = 72
ROOM_LEFT, ROOM_BELOW = 110, 110  # for the sparks; above and to the right is the edge of the screen
BOX_MIN, BOX_MAX = 240, 440
EMBLEM = 56
PAD = (BOX_H - EMBLEM) // 2
TEXT_LEFT = PAD + EMBLEM + 14
TEXT_RIGHT = 18

LIGHT = {Tier.BRONZE: QColor("#e08a45"), Tier.SILVER: QColor("#cfd8e6"), Tier.GOLD: QColor("#ffc93c")}
# from the hot core of the flames to their tips
FLAMES = {
    Tier.BRONZE: (QColor("#ffc48a"), QColor("#d9662a"), QColor("#7a2c12")),
    Tier.SILVER: (QColor("#f4f9ff"), QColor("#9db8de"), QColor("#4a628c")),
    Tier.GOLD: (QColor("#fff0b0"), QColor("#ff9d1e"), QColor("#b04008")),
}


class TrophyToast(Overlay):
    def __init__(self, n: TrophyNotification, speed: float = 1.0) -> None:
        super().__init__(n, BOX_MAX + 2 * GLOW + ROOM_LEFT, TOP + BOX_H + GLOW + ROOM_BELOW, speed)
        beat = BEATS[n.tier]
        self.length = beat.end
        self.moments = ((beat.hit, "hit"), (beat.charge, "finale"))
        self.border = ScreenBorder(QGuiApplication.primaryScreen().geometry(), LIGHT[n.tier])
        self._icon = QPixmap(str(n.icon_path)) if n.icon_path else QPixmap()
        self._title_font, self._detail_font = font(15, QFont.DemiBold), font(11)
        title, detail = QFontMetrics(self._title_font), QFontMetrics(self._detail_font)
        wanted = TEXT_LEFT + max(title.horizontalAdvance(n.title), detail.horizontalAdvance(n.detail)) + 2 + TEXT_RIGHT
        self._box_w = max(BOX_MIN, min(BOX_MAX, wanted))
        room = self._box_w - TEXT_LEFT - TEXT_RIGHT
        self._title = title.elidedText(n.title, Qt.ElideRight, room)
        self._detail = detail.elidedText(n.detail, Qt.ElideRight, room)

    def target_pos(self) -> QPoint:
        g = self._geo()
        return QPoint(g.right() + 1 - self.width(), g.top())

    def start(self) -> None:
        self.border.show()  # first, so the card stays above it
        super().start()

    def seek(self, t: float) -> None:
        super().seek(t)
        self.border.seek(border_light(self.n.tier, t), t, push(self.n.tier, t))

    def _done(self) -> None:
        self.border.close()
        super()._done()

    def box_rect(self) -> QRectF:
        w = BOX_H + (self._box_w - BOX_H) * toast_state(self.n.tier, self.t).box
        return QRectF(self.width() - GLOW - w, TOP, w, BOX_H)

    def text_rects(self) -> list[QRectF]:
        x, w = self.width() - GLOW - self._box_w + TEXT_LEFT, self._box_w - TEXT_LEFT - TEXT_RIGHT
        return [QRectF(x, TOP + 16, w, 22), QRectF(x, TOP + 39, w, 16)]

    def paintEvent(self, _event) -> None:
        s, box, light = toast_state(self.n.tier, self.t), self.box_rect(), LIGHT[self.n.tier]
        emblem = QRectF(box.left() + PAD, box.top() + PAD, EMBLEM, EMBLEM)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.save()
        tense = charge(self.n.tier, self.t)
        if tense > 0:  # trembles harder and swells as it fills with energy
            shake = 3.2 * tense
            p.translate(shake * math.sin(self.t * 83), shake * 0.8 * math.sin(self.t * 97 + 1))
            p.translate(box.center())
            p.scale(1 + 0.05 * tense, 1 + 0.05 * tense)
            p.translate(-box.center())
        solid = min(1.0, s.box * 5)  # alone, the trophy floats with no card behind it
        come = arrival(self.n.tier, self.t)
        self._paint_fire(p, box, emblem, come.scale, solid)
        paint_glow(p, box, light, s.glow * solid * (1 + 0.9 * s.impact + 1.3 * tense))
        paint_flash(p, emblem.center(), EMBLEM, light, 0.35 * s.glow * (1 - solid))
        if solid > 0:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(20, 21, 26, round(242 * solid)))
            p.drawRoundedRect(box, 12, 12)
            if tense > 0:
                p.setBrush(QColor(light.red(), light.green(), light.blue(), round(110 * tense)))
                p.drawRoundedRect(box, 12, 12)
        dx, dy = sway(self.t)  # the emblem floats in front of the card, the text in between
        emblem.translate(2.6 * dx * s.box, 1.8 * dy * s.box)
        self._paint_entrance(p, emblem, light)
        grow = EMBLEM * (0.09 * s.impact + (come.scale - 1) / 2)
        self._paint_emblem(p, emblem.adjusted(-grow, -grow, grow, grow), s.trophy, s.icon, come.turn)
        if s.text > 0:
            p.setClipRect(box)
            title, detail = (r.translated(1.2 * dx, 0.7 * dy) for r in self.text_rects())
            p.setPen(QColor(244, 245, 250, round(255 * s.text)))
            p.setFont(self._title_font)
            p.drawText(title, Qt.AlignLeft | Qt.AlignVCenter, self._title)
            tint = QColor(light)
            tint.setAlphaF(0.9 * s.text)
            p.setPen(tint)
            p.setFont(self._detail_font)
            p.drawText(detail, Qt.AlignLeft | Qt.AlignVCenter, self._detail)
        p.restore()
        full = QRectF(self.width() - GLOW - self._box_w, TOP, self._box_w, BOX_H)
        paint_blast(p, full, light, blast(self.n.tier, self.t), POWER[self.n.tier])
        p.end()

    def _paint_emblem(self, p: QPainter, rect: QRectF, trophy: float, icon: float, turn: float) -> None:
        if self._icon.isNull():
            trophy, icon = trophy + icon, 0.0  # nothing to change to: the trophy stays
        size = round(EMBLEM * 2 * SIZE[self.n.tier])
        metal = trophy_pixmap(self.n.tier, size)
        paint_turned(p, rect, metal, turn, trophy)
        polish = ramp(self.t, 0.1, BEATS[self.n.tier].open)
        if self.n.tier is Tier.SILVER and 0 < polish < 1:
            paint_turned(p, rect, self._polished(metal, polish), turn, trophy)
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
            paint_flash(p, center, 84, light, ramp(self.t, 0, 0.15) * (1 - ramp(self.t, 0.15, 0.6)))
            paint_sparks(p, center, light, ramp(self.t, 0.08, opens), seed=7, count=34, reach=104)

    def _polished(self, metal: QPixmap, k: float) -> QPixmap:
        return sheen(metal, k)

    def _paint_fire(self, p: QPainter, box: QRectF, emblem: QRectF, scale: float, solid: float) -> None:
        k, colors = fire(self.n.tier, self.t), FLAMES[self.n.tier]
        if solid < 1:  # around the trophy alone
            d = EMBLEM * (scale - 1) / 2
            p.save()
            p.setOpacity(1 - solid)
            paint_fire(p, emblem.adjusted(-d, -d, d, d), colors, k, self.t, round_base=True)
            p.restore()
        if solid > 0:
            p.save()
            p.setOpacity(solid)
            paint_fire(p, box, colors, k, self.t)
            p.restore()
