"""An original night valley for the trophy video: aurora, moon, mountains, a lake and lanterns, moving in parallax."""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPixmap, QRadialGradient

W, H = 1920, 1080
SHORE = 800            # where the lake begins
MOON = QPointF(400, 290)  # away from the Platinum, in the middle, and from the cards, on the right
WARM = QColor("#ffb45a")


def _clear(w: int, h: int) -> QPixmap:
    pm = QPixmap(w, h)
    pm.fill(Qt.transparent)
    return pm


def _painter(pm) -> QPainter:
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setPen(Qt.NoPen)
    return p


def _fade(color: QColor | str, alpha: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def _glow(size: int, color: QColor | str, stops) -> QPixmap:
    pm = _clear(size, size)
    g = QRadialGradient(QPointF(size / 2, size / 2), size / 2)
    for at, alpha in stops:
        g.setColorAt(at, _fade(color, alpha))
    p = _painter(pm)
    p.setBrush(g)
    p.drawRect(0, 0, size, size)
    p.end()
    return pm


class Valley:
    def __init__(self) -> None:
        rnd = random.Random(7)
        self._sky = self._paint_sky(rnd)
        self._twinkle = [(rnd.uniform(0, W), rnd.uniform(0, 520), rnd.uniform(0.8, 2.1), rnd.uniform(0, 6.3), rnd.uniform(0.8, 2.6))
                         for _ in range(150)]
        # far to near: color at the ridge, color in the mist, height, roughness, pixels per second
        self._ridges = [(self._ridge(*a), a[-1]) for a in (
            (1, "#6b5aa8", "#a882c4", 560, 150, 1.5), (2, "#4b3f8c", "#8d6bb5", 630, 135, 3.5),
            (3, "#332d6b", "#6c55a0", 690, 105, 6.5), (4, "#201e4c", "#473c80", 748, 70, 11.0))]
        self._trees = self._paint_trees(rnd)
        self._shore = self._paint_shore(rnd)
        self._halo = _glow(256, WARM, ((0, 0.85), (0.12, 0.5), (0.4, 0.14), (1, 0)))
        self._lanterns = [(rnd.uniform(0, W), rnd.uniform(0, 900), rnd.uniform(0.35, 1.0), rnd.uniform(0, 6.3)) for _ in range(34)]
        self._water = _clear(W, H - SHORE)
        p = _painter(self._water)
        g = QLinearGradient(0, 0, 0, H - SHORE)
        g.setColorAt(0, _fade("#1a1846", 0.25))
        g.setColorAt(1, _fade("#070818", 0.85))
        p.fillRect(self._water.rect(), g)
        p.end()

    # ---- still pictures
    def _paint_sky(self, rnd) -> QPixmap:
        pm = QPixmap(W, H)
        p = _painter(pm)
        g = QLinearGradient(0, 0, 0, SHORE)
        for at, color in ((0, "#070b26"), (0.3, "#171a52"), (0.55, "#4a2f86"), (0.75, "#a9549c"), (0.9, "#f08a7c"), (1, "#ffc48a")):
            g.setColorAt(at, QColor(color))
        p.fillRect(pm.rect(), g)
        for _ in range(420):
            p.setBrush(_fade("#ffffff", rnd.uniform(0.15, 0.6)))
            r = rnd.uniform(0.5, 1.2)
            p.drawEllipse(QPointF(rnd.uniform(0, W), rnd.uniform(0, 520) * rnd.random() ** 0.4), r, r)
        p.drawPixmap(QPointF(MOON.x() - 460, MOON.y() - 460), _glow(920, "#ffe9d2", ((0, 0.6), (0.22, 0.28), (0.5, 0.08), (1, 0))))
        m = QRadialGradient(MOON + QPointF(-30, -34), 190)
        for at, color in ((0, "#fffaf0"), (0.6, "#ffe6c8"), (1, "#e6b6a4")):
            m.setColorAt(at, QColor(color))
        p.setBrush(m)
        p.drawEllipse(MOON, 108, 108)
        for dx, dy, r in ((-38, -22, 20), (26, 30, 27), (40, -36, 13), (-14, 46, 11), (-60, 24, 9), (4, -58, 9)):
            p.setBrush(_fade("#c99a92", 0.28))
            p.drawEllipse(MOON + QPointF(dx, dy), r, r * 0.92)
        p.end()
        return pm

    def _ridge(self, seed: int, top: str, mist: str, base: float, height: float, speed: float) -> QPixmap:
        rnd = random.Random(seed * 31)
        width = W + round(speed * 60) + 8
        points = [0.5, 0.5]
        rough = 0.55
        while len(points) < 1025:  # midpoint displacement: peaks that look like rock, not like waves
            points = [v for a, b in zip(points, points[1:]) for v in (a, (a + b) / 2 + rnd.uniform(-rough, rough))] + [points[-1]]
            rough *= 0.52
        low, high = min(points), max(points)
        path = QPainterPath(QPointF(0, H))
        for i, v in enumerate(points):
            path.lineTo(i * width / (len(points) - 1), base - height * ((v - low) / (high - low) - 0.35) * 1.5)
        path.lineTo(width, H)
        path.closeSubpath()
        pm = _clear(width, H)
        p = _painter(pm)
        g = QLinearGradient(0, base - height, 0, SHORE)
        g.setColorAt(0, QColor(top))
        g.setColorAt(1, QColor(mist))
        p.setBrush(g)
        p.drawPath(path)
        p.end()
        return pm

    @staticmethod
    def _pine(p: QPainter, x: float, y: float, h: float) -> None:
        path = QPainterPath()
        for k in range(6):  # tiers of branches, wider and wider
            top, w = y - h + h * 0.15 * k, h * (0.06 + 0.042 * k)
            path.moveTo(x, top)
            path.lineTo(x + w, top + h * 0.24)
            path.lineTo(x - w, top + h * 0.24)
            path.closeSubpath()
        path.addRect(x - h * 0.015, y - h * 0.1, h * 0.03, h * 0.12)
        path.setFillRule(Qt.WindingFill)
        p.drawPath(path)

    def _paint_trees(self, rnd) -> QPixmap:
        pm = _clear(W + 1200, SHORE + 20)
        p = _painter(pm)
        g = QLinearGradient(0, 620, 0, SHORE)
        g.setColorAt(0, QColor("#15143a"))
        g.setColorAt(1, QColor("#1d1a48"))
        p.setBrush(g)
        x = 0.0
        while x < pm.width():
            self._pine(p, x, SHORE + 8, 46 + 62 * (0.5 + 0.5 * math.sin(x / 170)) * rnd.uniform(0.55, 1.15))
            x += rnd.uniform(11, 27)
        p.end()
        return pm

    def _paint_shore(self, rnd) -> QPixmap:
        """The near hill with the traveler, still while everything else moves."""
        pm = _clear(W, H)
        p = _painter(pm)
        hill = QPainterPath(QPointF(0, H))
        hill.lineTo(0, 850)
        hill.cubicTo(QPointF(190, 800), QPointF(330, 838), QPointF(520, 930))
        hill.cubicTo(QPointF(660, 1000), QPointF(820, 1040), QPointF(1010, H))
        hill.closeSubpath()
        right = QPainterPath(QPointF(W, H))
        right.lineTo(W, 905)
        right.cubicTo(QPointF(1790, 925), QPointF(1660, 1010), QPointF(1500, H))
        right.closeSubpath()
        p.setBrush(QColor("#090a20"))
        p.drawPath(hill)
        p.drawPath(right)
        for x, y, h in ((40, 870, 400), (118, 862, 270), (1888, 940, 470), (1800, 955, 300), (1726, 985, 190)):
            self._pine(p, x, y, h)
        for _ in range(260):  # grass
            x = rnd.uniform(0, 620)
            y = next((yy for yy in range(790, H, 2) if hill.contains(QPointF(x, yy))), 900)
            lean = rnd.uniform(-7, 7)
            t = QPainterPath(QPointF(x - 1.6, y + 5))
            t.quadTo(QPointF(x, y - 6), QPointF(x + lean, y - rnd.uniform(8, 22)))
            t.quadTo(QPointF(x + 1.5, y - 5), QPointF(x + 2, y + 5))
            p.drawPath(t)
        x, y = 318, 838  # the traveler: a cloak, a hood and an arm that holds the lantern
        cloak = QPainterPath(QPointF(x - 32, y + 8))
        cloak.cubicTo(QPointF(x - 26, y - 50), QPointF(x - 20, y - 92), QPointF(x - 6, y - 104))
        cloak.cubicTo(QPointF(x - 14, y - 132), QPointF(x + 16, y - 142), QPointF(x + 18, y - 112))
        cloak.cubicTo(QPointF(x + 30, y - 84), QPointF(x + 28, y - 40), QPointF(x + 34, y + 8))
        cloak.closeSubpath()
        p.drawPath(cloak)
        arm = QPainterPath(QPointF(x + 14, y - 92))
        arm.lineTo(x + 54, y - 84)
        arm.lineTo(x + 54, y - 77)
        arm.lineTo(x + 14, y - 74)
        arm.closeSubpath()
        p.drawPath(arm)
        self.lamp = QPointF(x + 53, y - 56)
        p.setBrush(QColor("#ffe2a6"))
        p.drawRoundedRect(QRectF(self.lamp.x() - 8, self.lamp.y() - 11, 16, 22), 4, 4)
        p.setBrush(QColor("#090a20"))
        p.drawRect(QRectF(self.lamp.x() - 10, self.lamp.y() - 14, 20, 4))
        p.drawRect(QRectF(self.lamp.x() - 10, self.lamp.y() + 10, 20, 4))
        p.end()
        return pm

    # ---- one moment
    def _aurora(self, t: float) -> QImage:
        """Small and soft, then stretched: curtains of light that sway."""
        w, h = 384, 120
        img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        for k, (color, y0, reach) in enumerate((("#4dffc3", 66, 52), ("#7a8cff", 52, 46), ("#d77bff", 42, 36))):
            for x in range(0, w, 2):
                wave = math.sin(x / 47 + t * 0.35 + k * 1.9) + 0.6 * math.sin(x / 19 - t * 0.5 + k)
                force = (0.5 + 0.5 * math.sin(x / 31 + t * 0.6 + k * 2.3)) * (0.55 + 0.45 * math.sin(x / 7.3 + t * 1.1 + k))
                force *= math.sin(math.pi * x / w) ** 0.7
                if force <= 0:
                    continue
                foot = y0 + 13 * wave
                g = QLinearGradient(0, foot - reach, 0, foot + 7)
                g.setColorAt(0, _fade(color, 0))
                g.setColorAt(0.8, _fade(color, 0.36 * force))
                g.setColorAt(1, _fade(color, 0))
                p.fillRect(QRectF(x, foot - reach, 2, reach + 7), g)
        p.end()
        return img

    def paint(self, t: float) -> QImage:
        img = QImage(W, H, QImage.Format_RGB32)
        p = _painter(img)
        p.drawPixmap(0, 0, self._sky)
        p.setCompositionMode(QPainter.CompositionMode_Screen)
        p.drawImage(QRectF(-20, -10, W + 40, 520), self._aurora(t))
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        for x, y, r, phase, speed in self._twinkle:
            p.setBrush(_fade("#ffffff", 0.25 + 0.65 * (0.5 + 0.5 * math.sin(phase + t * speed))))
            p.drawEllipse(QPointF(x, y), r, r)
        for pm, speed in self._ridges:
            p.drawPixmap(QPointF(-speed * t, 0), pm)
        p.drawPixmap(QPointF(-17 * t, 0), self._trees)
        for x, y, size, phase in self._lanterns:
            px = (x - (6 + 14 * size) * t) % (W + 200) - 100 + 16 * math.sin(phase + t * 0.7)
            py = 760 - (y + (14 + 20 * size) * t) % 760
            self._lantern(p, px, py, size, t + phase, min(1.0, (760 - py) / 90, py / 60))
        p.end()
        mirror = img.copy(0, 2 * SHORE - H, W, H - SHORE).flipped(Qt.Vertical)
        p = _painter(img)
        for y in range(0, H - SHORE, 3):  # the reflection, broken by the ripples
            shift = (1 + y / 45) * math.sin(y / 5.5 + t * 2.1) + (y / 70) * math.sin(y / 13 - t * 1.3)
            p.drawImage(QPointF(shift, SHORE + y), mirror, QRectF(0, y, W, 3))
        p.drawPixmap(0, SHORE, self._water)
        p.drawPixmap(0, 0, self._shore)
        flame = 1 + 0.07 * math.sin(t * 9) + 0.05 * math.sin(t * 5.3)
        r = 130 * flame
        p.setCompositionMode(QPainter.CompositionMode_Screen)
        p.drawPixmap(QRectF(self.lamp.x() - r, self.lamp.y() - r, 2 * r, 2 * r), self._halo, QRectF(self._halo.rect()))
        p.end()
        return img

    def _lantern(self, p: QPainter, x: float, y: float, size: float, t: float, alpha: float) -> None:
        if alpha <= 0:
            return
        p.save()
        p.setOpacity(alpha * (0.55 + 0.45 * size))
        r = 62 * size * (1 + 0.06 * math.sin(t * 6))
        p.drawPixmap(QRectF(x - r, y - r, 2 * r, 2 * r), self._halo, QRectF(self._halo.rect()))
        w, h = 13 * size, 18 * size
        body = QPainterPath(QPointF(x - w * 0.7, y + h / 2))
        body.cubicTo(QPointF(x - w * 1.15, y - h * 0.2), QPointF(x - w * 0.8, y - h * 0.75), QPointF(x, y - h * 0.75))
        body.cubicTo(QPointF(x + w * 0.8, y - h * 0.75), QPointF(x + w * 1.15, y - h * 0.2), QPointF(x + w * 0.7, y + h / 2))
        body.closeSubpath()
        g = QLinearGradient(0, y - h * 0.75, 0, y + h / 2)
        g.setColorAt(0, QColor("#e8743a"))
        g.setColorAt(1, QColor("#ffe9a8"))
        p.setBrush(g)
        p.drawPath(body)
        p.restore()
