"""Light all around the screen, in the trophy's color, with embers at three depths (parallax).

Four thin windows, one per side: nothing covers the middle of the game, and little is repainted.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from functools import lru_cache

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from guide2achieve.core.reveal import sway
from guide2achieve.ui.effects import soft_light
from guide2achieve.ui.overlay_base import make_click_through

DEPTH = 110
FADE = ((0.0, 0.85), (0.06, 0.6), (0.25, 0.28), (0.6, 0.07), (1.0, 0.0))  # distance from the edge → light


@dataclass(frozen=True)
class Layer:
    depth: float   # 0 far .. 1 near: how much it follows the camera and the impacts
    speed: float   # pixels per second, upward
    size: float
    light: float
    spacing: int   # pixels of border per ember


LAYERS = (Layer(0.2, 24, 6, 0.55, 42), Layer(0.5, 62, 13, 0.6, 70), Layer(1.0, 150, 30, 0.42, 130))


@lru_cache(maxsize=16)
def _places(width: int, height: int, layer: Layer) -> tuple[tuple[float, float, float], ...]:
    """Fixed spots along the border (x, y) and a brightness for each ember."""
    rng = random.Random(round(layer.speed) * 31 + width + height)
    spots = []
    for _ in range(round(2 * (width + height) / layer.spacing)):
        inward, along = rng.uniform(0, DEPTH), rng.uniform(0, 2 * (width + height))
        if along < 2 * height:
            x, y = (inward if along < height else width - inward), along % height
        else:
            x, y = (along - 2 * height) % width, (inward if along - 2 * height < width else height - inward)
        spots.append((x, y, rng.uniform(0.5, 1.0)))
    return tuple(spots)


def embers(screen: QRect, layer: Layer, t: float, push: float) -> list[tuple[QPointF, float]]:
    """Where each ember of a layer is and how bright; dark away from the border."""
    w, h = screen.width(), screen.height()
    dx, dy = (v * reach * layer.depth for v, reach in zip(sway(t), (26, 16)))
    zoom = 1 + 0.07 * push * layer.depth
    rise, left, top_edge = t * layer.speed, screen.left(), screen.top()
    out = []
    for x0, y0, bright in _places(w, h, layer):
        x, y = x0 + dx, y0 + dy
        if min(x0, w - x0) < DEPTH:  # the sides: all the way up
            y = (y - rise) % h
        else:  # top and bottom: within the band, dark at both ends of it
            top = y0 < h / 2
            inside = ((y0 if top else h - y0) + (-rise if top else rise)) % DEPTH
            bright *= min(1.0, inside / 18, (DEPTH - inside) / 18)
            y = inside if top else h - inside
        x, y = w / 2 + (x - w / 2) * zoom, h / 2 + (y - h / 2) * zoom
        near = max(0.0, 1 - min(x, y, w - x, h - y) / DEPTH)
        out.append((QPointF(left + x, top_edge + y), bright * near ** 0.8))
    return out


class _Strip(QWidget):
    def __init__(self, area: QRect, screen: QRect, color: QColor) -> None:
        super().__init__(None)
        make_click_through(self)
        self.setGeometry(area)
        self._area = area
        self._dot = soft_light(color.lighter(125).rgb())
        self.strength = 0.0
        self.embers: list[tuple[Layer, list[tuple[QPointF, float]]]] = []
        self._image = self._render(area, screen, color)

    def _render(self, area: QRect, screen: QRect, color: QColor) -> QPixmap:
        pm = QPixmap(area.size())
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.translate(-area.topLeft())
        s = QRectF(screen)
        sides = ((s.topLeft(), QPointF(0, 1), QRectF(s.left(), s.top(), s.width(), DEPTH)),
                 (s.bottomLeft(), QPointF(0, -1), QRectF(s.left(), s.bottom() - DEPTH, s.width(), DEPTH)),
                 (s.topLeft(), QPointF(1, 0), QRectF(s.left(), s.top(), DEPTH, s.height())),
                 (s.topRight(), QPointF(-1, 0), QRectF(s.right() - DEPTH, s.top(), DEPTH, s.height())))
        for edge, inward, band in sides:  # each window paints its part of the whole frame, so corners match
            g = QLinearGradient(edge, edge + inward * DEPTH)
            for stop, alpha in FADE:
                c = QColor(color)
                c.setAlphaF(alpha)
                g.setColorAt(stop, c)
            p.fillRect(band, g)
        p.end()
        return pm

    def paintEvent(self, _event) -> None:
        if self.strength <= 0:
            return
        p = QPainter(self)
        p.setOpacity(self.strength)
        p.drawPixmap(0, 0, self._image)
        p.translate(-self._area.topLeft())
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        dot, source = self._dot, QRectF(self._dot.rect())
        boost = min(1.0, 0.25 + 1.2 * self.strength)
        for layer, lights in self.embers:
            r = layer.size
            seen = QRectF(self._area).adjusted(-r, -r, r, r)
            for at, light in lights:
                if seen.contains(at):
                    p.setOpacity(boost * layer.light * light)
                    p.drawPixmap(QRectF(at.x() - r, at.y() - r * 1.2, 2 * r, 2.4 * r), dot, source)
        p.end()


class ScreenBorder:
    def __init__(self, screen: QRect, color: QColor) -> None:
        self._screen = screen
        x, y, w, h = screen.getRect()
        areas = (QRect(x, y, w, DEPTH), QRect(x, y + h - DEPTH, w, DEPTH),
                 QRect(x, y + DEPTH, DEPTH, h - 2 * DEPTH), QRect(x + w - DEPTH, y + DEPTH, DEPTH, h - 2 * DEPTH))
        self.strips = [_Strip(a, screen, color) for a in areas]

    def show(self) -> None:
        for s in self.strips:
            s.show()

    def seek(self, strength: float, t: float, push: float) -> None:
        if strength <= 0 and all(s.strength <= 0 for s in self.strips):
            return
        lit = [] if strength <= 0 else [(layer, [e for e in embers(self._screen, layer, t, push) if e[1] > 0.02])
                                        for layer in LAYERS]
        for s in self.strips:
            s.strength, s.embers = strength, lit
            s.update()

    def close(self) -> None:
        for s in self.strips:
            s.close()
            s.deleteLater()
        self.strips = []
