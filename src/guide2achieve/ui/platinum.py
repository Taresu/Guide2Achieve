"""The Platinum: its own scene in the middle of the screen, which stays until the player closes it."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap, QRadialGradient

from guide2achieve import strings
from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import PLATINUM_CALM, PLATINUM_CLOSE, PLATINUM_FLASH, PLATINUM_TOLD, journey_state, platinum_state, ramp
from guide2achieve.core.tiers import format_percent
from guide2achieve.ui.click_area import ClickArea
from guide2achieve.ui.effects import paint_flash, paint_motes, paint_pixmap, paint_rays, paint_shards, paint_sparks
from guide2achieve.ui.hold_close import HoldToClose
from guide2achieve.ui.overlay_base import FRAME_MS, Overlay, fit_scale, font, scaled
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.trophies import trophy_pixmap

W, H = 760, 680
BIGGER = 1.25  # than the design, on a 1080p screen
TROPHY = 160
CENTER = QPointF(W / 2, 262)
TOP = QPointF(W / 2, 112)  # where the trophy goes when the story begins
TOP_SIZE = 0.56
RISE = 206  # how far the words follow it
COLUMN = 540
TEXT_W = 640
CALM_MS = 33  # half the frames while nothing but light moves
LIGHT = QColor("#b9cbff")


class PlatinumScene(Overlay):
    closing = Signal()  # the farewell begins

    def __init__(self, n: TrophyNotification, speed: float = 1.0, gamepad=None, keyboard: bool = True,
                 fallback_s: float = 30.0) -> None:
        geo = self._screen()
        self._k = fit_scale(BIGGER, W, H, geo.width(), geo.height())
        super().__init__(n, round(W * self._k), round(H * self._k), speed)
        self.hit = PLATINUM_FLASH
        self.gamepad = gamepad
        self.click_area: ClickArea | None = None
        self._fallback = fallback_s
        self._left: float | None = None  # when the farewell began
        self._ring = 0.0
        self._fonts = (font(34, QFont.Bold), font(20, QFont.DemiBold), font(14))
        self._fonts[0].setLetterSpacing(QFont.PercentageSpacing, 118)
        self._hint_font = font(12)
        self.headline = QFontMetrics(self._fonts[1]).elidedText(n.headline, Qt.ElideRight, TEXT_W)
        self._detail = QFontMetrics(self._fonts[2]).elidedText(n.detail, Qt.ElideRight, TEXT_W)
        self._hint_w = QFontMetrics(self._hint_font).horizontalAdvance(strings.PLATINUM_CLOSE_HINT) + 58
        self._trophy = trophy_pixmap(n.tier, TROPHY * 2)
        self._shade = self._render_shade()
        self._shade_told = self._render_shade(((0, 0.88), (0.6, 0.84), (0.78, 0.55), (0.92, 0.12), (1, 0)))
        self._story = n.journey if n.journey is not None and self._tells(n.journey) else None
        self._story_fonts = (font(26, QFont.Bold), font(12), font(13, QFont.DemiBold))
        self._prepare_story()
        self._listening = False
        self.holding = HoldToClose(keyboard=keyboard)
        self.holding.progress.connect(self._on_ring)
        self.holding.completed.connect(self.request_close)

    @staticmethod
    def _screen():
        from PySide6.QtGui import QGuiApplication

        return QGuiApplication.primaryScreen().availableGeometry()

    @staticmethod
    def _tells(j) -> bool:
        return bool(j.minutes or j.days or j.launches or j.rarest or j.first)

    def _render_shade(self, stops=((0, 0.8), (0.35, 0.72), (0.6, 0.42), (0.82, 0.12), (1, 0))) -> QPixmap:
        """A darkness with no border, so the words read over any game."""
        pm = QPixmap(W, H)
        pm.fill(Qt.transparent)
        g = QRadialGradient(QPointF(0, 0), 1)
        for stop, alpha in stops:
            g.setColorAt(stop, QColor(7, 9, 22, round(255 * alpha)))
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.translate(W / 2, H / 2)
        p.scale(W / 2, H / 2)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), 1, 1)
        p.end()
        return pm

    def target_pos(self) -> QPoint:
        c = self._geo().center()
        return QPoint(c.x() - self.width() // 2, c.y() - self.height() // 2)

    # ---- closing
    def accept_clicks(self) -> None:
        self.click_area = ClickArea()
        self.click_area.clicked.connect(self.request_close)

    def request_close(self) -> None:
        if self._left is not None:
            return
        self._left = self.t
        self.holding.stop()
        self.closing.emit()

    def _reachable(self) -> bool:
        return self.holding.keyboard_ok or (self.gamepad is not None and bool(self.gamepad.active_devices()))

    def _tick(self) -> None:
        super()._tick()
        if self._over:
            return
        if self._left is not None:
            if self.t >= self._left + PLATINUM_CLOSE:
                self._done()
        elif self.n.stay is not None and self.t >= self.n.stay:  # the player didn't ask for this one
            self.request_close()
        elif self.t >= self._fallback and not self._reachable():  # never stuck on the screen
            self.request_close()

    def _on_ring(self, k: float) -> None:
        self._ring = k
        self.update()

    def seek(self, t: float) -> None:
        super().seek(t)
        if t >= PLATINUM_CALM and not self._listening and self._left is None and self._clock.isValid():
            self._listening = True  # only now: in a fight, the run button must not close what wasn't seen
            self.holding.start(self.gamepad.raw if self.gamepad is not None else None)
        moving = PLATINUM_TOLD if self._story is not None else PLATINUM_CALM + 1
        calm = t > moving and self._left is None
        self._timer.setInterval(CALM_MS if calm else FRAME_MS)
        if self.click_area is not None and self._clock.isValid():
            ready = t > PLATINUM_CALM and self._left is None
            if ready and not self.click_area.isVisible():
                self.click_area.setGeometry(self.hint_rect().toRect().translated(self.pos()))
                self.click_area.show()
                self.click_area.raise_()
            elif not ready:
                self.click_area.hide()

    def to_top(self) -> None:
        super().to_top()
        if self.click_area is not None and self.click_area.isVisible():
            self.click_area.raise_()

    def _done(self) -> None:
        self.holding.stop()
        if self.click_area is not None:
            self.click_area.close()
            self.click_area.deleteLater()
            self.click_area = None
        super()._done()

    # ---- painting
    def _lines(self) -> list[QRectF]:
        x = (W - TEXT_W) / 2
        return [QRectF(x, 364, TEXT_W, 46), QRectF(x, 414, TEXT_W, 28), QRectF(x, 446, TEXT_W, 22)]

    def _hint(self) -> QRectF:
        return QRectF((W - self._hint_w) / 2, 558, self._hint_w, 36)

    def text_rects(self) -> list[QRectF]:
        return [scaled(r, self._k) for r in self._lines()]

    def hint_rect(self) -> QRectF:
        return scaled(self._hint(), self._k)

    def paintEvent(self, _event) -> None:
        t, s = self.t, platinum_state(self.t)
        bye = 0.0 if self._left is None else ramp(t, self._left, self._left + PLATINUM_CLOSE)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self._k, self._k)
        p.setOpacity(1 - bye ** 2)
        p.save()
        p.setOpacity(p.opacity() * ramp(t, 0, 0.6))
        p.drawPixmap(0, 0, self._shade)
        p.restore()
        story = journey_state(t) if self._story is not None else None
        move = story.move if story is not None else 0.0
        if move > 0:
            p.save()
            p.setOpacity(p.opacity() * move)
            p.drawPixmap(0, 0, self._shade_told)
            p.restore()
        center = CENTER + (TOP - CENTER) * move
        near = 1 - (1 - TOP_SIZE) * move  # everything around the trophy shrinks with it
        paint_shards(p, CENTER, 290, LIGHT, s.shards, seed=11)
        paint_rays(p, center, 238 - 130 * move, LIGHT, s.rays * (0.75 + 0.5 * s.pulse), 9 * t)
        paint_flash(p, center, 130 * near, LIGHT, 0.3 * s.trophy + 0.25 * s.pulse + 0.5 * bye)
        paint_flash(p, CENTER, 145 + 75 * s.flash, LIGHT, s.flash)
        paint_sparks(p, CENTER, LIGHT, s.sparks, seed=5, count=54, reach=225)
        paint_motes(p, center, 170 * near, LIGHT, t, s.hint * (1 - bye), seed=3)
        size = TROPHY * s.scale * near * (1 + 0.05 * s.pulse + 0.12 * bye) / 2
        paint_pixmap(p, QRectF(center.x() - size, center.y() - size, 2 * size, 2 * size), self._trophy, s.trophy)
        words = zip(self._lines(), (self.n.title, self.headline, self._detail), self._fonts,
                    (QColor("#f4f7ff"), QColor("#dfe7ff"), QColor(255, 255, 255, 180)),
                    (s.lines[0], s.lines[1], s.lines[2] * (1 - move)))  # the count makes room for the numbers
        for rect, text, face, color, k in words:
            if k > 0:
                color.setAlphaF(color.alphaF() * k)
                p.setPen(color)
                p.setFont(face)
                p.drawText(rect.translated(0, 8 * (1 - min(1.0, k + move)) ** 2 - RISE * move), Qt.AlignCenter, text)
        if story is not None and move > 0:
            self._paint_story(p, story)
        if s.hint > 0 or self._ring > 0:
            self._paint_hint(p, max(s.hint, min(1.0, self._ring * 4)) * (1 - bye))
        p.end()

    # ---- the story of the game
    def _prepare_story(self) -> None:
        """Pictures, names cut to their room, and where each part goes."""
        self._rare: list[tuple[QPixmap, str, float]] = []
        self._ends: list[str] = []
        self._at: dict[str, list[QRectF]] = {"stats": [], "rarest": [], "ends": []}
        j = self._story
        if j is None:
            return
        left, y = (W - COLUMN) / 2, 250
        stats = self.stat_texts(1.0)
        if stats:
            w = COLUMN / len(stats)
            self._at["stats"] = [QRectF(left + i * w, y, w, 54) for i in range(len(stats))]
            y += 70
        names = QFontMetrics(self._story_fonts[2])
        for i, r in enumerate(j.rarest):
            picture = QPixmap(str(r.icon)) if r.icon is not None else QPixmap()
            self._rare.append((picture, names.elidedText(r.name, Qt.ElideRight, COLUMN - 44 - 190), r.percent))
            self._at["rarest"].append(QRectF(left, y + 24 + i * 42, COLUMN, 36))
        if j.rarest:
            y += 24 + 42 * len(j.rarest) + 8
        small = QFontMetrics(self._story_fonts[1])
        ends = [(text, end) for text, end in ((strings.JOURNEY_FIRST, j.first), (strings.JOURNEY_LAST, j.last)) if end]
        w = COLUMN / max(1, len(ends))
        for i, (text, (name, at)) in enumerate(ends):
            date = datetime.fromtimestamp(at).strftime(strings.DATE_FORMAT)
            room = int(w - 16) - small.horizontalAdvance(text.format(name="", date=date))
            self._ends.append(text.format(name=small.elidedText(name, Qt.ElideRight, room), date=date))
            self._at["ends"].append(QRectF(left + i * w, y, w, 20))

    def stat_texts(self, k: float) -> list[tuple[str, str]]:
        """The numbers on their way up, `k` from 0 to 1, with what they count."""
        j, out = self._story, []
        if j is None:
            return out
        if j.minutes:
            now = j.minutes * k
            hours = f"{now / 60:.1f}".removesuffix(".0") if j.minutes < 6000 else f"{now / 60:.0f}"
            out.append((f"{now:.0f} min" if j.minutes < 60 else strings.decimal(hours) + " h", strings.JOURNEY_PLAYED))
        for n, words in ((j.days, strings.JOURNEY_DAYS), (j.launches, strings.JOURNEY_OPENED)):
            if n:
                out.append((f"{n * k:.0f}", words[n != 1]))
        return out

    def journey_rects(self) -> list[QRectF]:
        return [r for part in self._at.values() for r in part]

    def journey_names(self) -> list[str]:
        return [name for _picture, name, _percent in self._rare]

    def _paint_story(self, p: QPainter, s) -> None:
        number, small, strong = self._story_fonts
        for i, rect in enumerate(self._at["stats"]):
            value, label = self.stat_texts(s.stats[i])[i]
            self._text(p, rect.adjusted(0, 0, 0, -20), value, number, QColor("#f4f7ff"), s.stats[i], Qt.AlignCenter)
            self._text(p, rect.adjusted(0, 34, 0, 0), label, small, QColor(255, 255, 255, 165), s.stats[i], Qt.AlignCenter)
        if self._rare:
            first = self._at["rarest"][0]
            self._text(p, QRectF(first.left(), first.top() - 24, COLUMN, 18), strings.JOURNEY_RAREST, small,
                       QColor("#b9cbff"), s.rarest[0], Qt.AlignLeft | Qt.AlignVCenter)
        for rect, (picture, name, percent), k in zip(self._at["rarest"], self._rare, s.rarest):
            r = rect.translated(14 * (1 - k), 0)
            paint_pixmap(p, QRectF(r.left(), r.top() + 2, 32, 32), self._trophy if picture.isNull() else picture, k)
            self._text(p, r.adjusted(44, 0, -190, 0), name, strong, QColor("#f4f7ff"), k, Qt.AlignLeft | Qt.AlignVCenter)
            color = rarity_color(percent)
            bar = QRectF(r.right() - 180, r.center().y() - 2, 120, 4)
            p.save()
            p.setOpacity(p.opacity() * k)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 34))
            p.drawRoundedRect(bar, 2, 2)
            p.setBrush(color)
            p.drawRoundedRect(QRectF(bar.left(), bar.top(), max(4.0, bar.width() * min(100.0, percent) / 100 * k), 4), 2, 2)
            p.restore()
            self._text(p, r.adjusted(COLUMN - 54, 0, 0, 0), format_percent(percent), small, color, k, Qt.AlignRight | Qt.AlignVCenter)
        for rect, text in zip(self._at["ends"], self._ends):
            self._text(p, rect, text, small, QColor(255, 255, 255, 165), s.ends, Qt.AlignCenter)

    @staticmethod
    def _text(p: QPainter, rect: QRectF, text: str, face: QFont, color: QColor, k: float, align) -> None:
        if k <= 0:
            return
        shown = QColor(color)
        shown.setAlphaF(color.alphaF() * k)
        p.setPen(shown)
        p.setFont(face)
        p.drawText(rect, align, text)

    def _paint_hint(self, p: QPainter, k: float) -> None:
        r = self._hint()
        p.save()
        p.setOpacity(p.opacity() * k)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 22))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        ring = QRectF(r.left() + 8, r.top() + 8, 20, 20)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 60), 2))
        p.drawEllipse(ring)
        if self._ring > 0:
            p.setPen(QPen(LIGHT, 2.6, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ring, 90 * 16, round(-360 * 16 * self._ring))
        if self.click_area is not None:
            x = ring.adjusted(6.5, 6.5, -6.5, -6.5)
            p.setPen(QPen(QColor(255, 255, 255, 215), 1.6, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(x.topLeft(), x.bottomRight())
            p.drawLine(x.topRight(), x.bottomLeft())
        p.setPen(QColor(255, 255, 255, 190))
        p.setFont(self._hint_font)
        p.drawText(r.adjusted(38, 0, -12, 0), Qt.AlignVCenter | Qt.AlignLeft, strings.PLATINUM_CLOSE_HINT)
        p.restore()
