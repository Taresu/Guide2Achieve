"""Light effects of the trophy reveals. Each one depends only on its progress, so any frame can be redrawn."""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen, QPixmap, QRadialGradient


def _with_alpha(color: QColor, alpha: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def paint_pixmap(p: QPainter, rect: QRectF, pixmap: QPixmap, opacity: float = 1.0) -> None:
    """Centered in `rect`, keeping its proportions."""
    if pixmap.isNull() or opacity <= 0:
        return
    k = min(rect.width() / pixmap.width(), rect.height() / pixmap.height())
    w, h = pixmap.width() * k, pixmap.height() * k
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setOpacity(p.opacity() * opacity)
    p.drawPixmap(QRectF(rect.center().x() - w / 2, rect.center().y() - h / 2, w, h), pixmap, QRectF(pixmap.rect()))
    p.restore()


def paint_turned(p: QPainter, rect: QRectF, pixmap: QPixmap, degrees: float, opacity: float = 1.0) -> None:
    """Like paint_pixmap, turned around its vertical axis: narrower, and darker edge-on."""
    facing = abs(math.cos(math.radians(degrees)))
    if facing > 0.999:
        paint_pixmap(p, rect, pixmap, opacity)
        return
    if pixmap.isNull():
        return
    shaded = QPixmap(pixmap)
    q = QPainter(shaded)
    q.setCompositionMode(QPainter.CompositionMode_SourceAtop)
    q.fillRect(shaded.rect(), QColor(40, 20, 0, round(120 * (1 - facing))))
    q.end()
    p.save()
    p.translate(rect.center())
    p.scale(max(0.06, facing), 1)
    p.translate(-rect.center())
    paint_pixmap(p, rect, shaded, opacity)
    p.restore()


def paint_glow(p: QPainter, rect: QRectF, color: QColor, strength: float, size: int = 24, radius: float = 12) -> None:
    """Soft light around a rounded rectangle, gone at `size` pixels from it."""
    if strength <= 0:
        return
    p.save()
    p.setBrush(Qt.NoBrush)
    for i in range(size):
        k = 1 - i / size
        p.setPen(QPen(_with_alpha(color, 0.55 * strength * k ** 2.4), 1.6))
        d = i + 0.5
        p.drawRoundedRect(rect.adjusted(-d, -d, d, d), radius + d, radius + d)
    p.restore()


def paint_flash(p: QPainter, center: QPointF, radius: float, color: QColor, k: float) -> None:
    """A burst of light; `k` is its strength."""
    if k <= 0:
        return
    g = QRadialGradient(center, radius)
    g.setColorAt(0, QColor(255, 255, 255, round(240 * k)))
    g.setColorAt(0.35, _with_alpha(color, 0.75 * k))
    g.setColorAt(0.7, _with_alpha(color, 0.2 * k))  # no visible rim
    g.setColorAt(1, _with_alpha(color, 0))
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(center, radius, radius)
    p.restore()


def paint_sparks(p: QPainter, center: QPointF, color: QColor, k: float, seed: int, count: int = 22,
                 reach: float = 54) -> None:
    """Sparks that fly out, slow down and fade; `k` goes from 0 to 1."""
    if not 0 < k < 1:
        return
    rng = random.Random(seed)
    p.save()
    for _ in range(count):
        angle, far, size = rng.uniform(0, 2 * math.pi), rng.uniform(0.55, 1), rng.uniform(1.0, 2.2)
        d = reach * far * (1 - (1 - k) ** 3)
        tail = d - 7 * (1 - k)
        direction = QPointF(math.cos(angle), math.sin(angle))
        p.setPen(QPen(_with_alpha(color, (1 - k) ** 1.2), size, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(center + direction * tail, center + direction * d)
    p.restore()


def paint_ember(p: QPainter, center: QPointF, radius: float, color: QColor, k: float) -> None:
    """A warm light that kindles, swells and settles; `k` goes from 0 to 1."""
    if not 0 < k < 1:
        return
    strength = math.sin(math.pi * k ** 0.7)
    paint_flash(p, center, radius * (0.55 + 0.45 * k), color, 0.6 * strength)


def paint_sheen(p: QPainter, rect: QRectF, pixmap: QPixmap, k: float) -> None:
    """A band of light that crosses the metal, and only the metal; `k` goes from 0 to 1."""
    if not 0 < k < 1 or pixmap.isNull():
        return
    lit = QPixmap(pixmap.size())
    lit.setDevicePixelRatio(pixmap.devicePixelRatio())
    lit.fill(Qt.transparent)
    w, h = pixmap.width(), pixmap.height()
    x = (k * 1.8 - 0.4) * w
    band = QLinearGradient(QPointF(x - 0.22 * w, 0), QPointF(x + 0.22 * w, 0.18 * h))
    band.setColorAt(0, QColor(255, 255, 255, 0))
    band.setColorAt(0.5, QColor(255, 255, 255, 235))
    band.setColorAt(1, QColor(255, 255, 255, 0))
    q = QPainter(lit)
    q.fillRect(lit.rect(), band)
    q.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    q.drawPixmap(0, 0, pixmap)
    q.end()
    paint_pixmap(p, rect, lit)


def paint_shards(p: QPainter, center: QPointF, reach: float, color: QColor, k: float, seed: int, count: int = 30) -> None:
    """Crystals that turn and converge on the center, faster and faster; `k` goes from 0 to 1."""
    if not 0 < k < 1:
        return
    rng = random.Random(seed)
    p.save()
    p.setPen(Qt.NoPen)
    for _ in range(count):
        angle, far, size = rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 1), rng.uniform(4, 9)
        spin, wait = rng.uniform(-200, 200), rng.uniform(0, 0.35)
        own = max(0.0, (k - wait) / (1 - wait))
        if own <= 0:
            continue
        d, a = reach * far * (1 - own ** 2.2), angle + 0.9 * own
        p.save()
        p.translate(center.x() + d * math.cos(a), center.y() + d * 0.75 * math.sin(a))
        p.rotate(math.degrees(a) + spin * own)
        p.setBrush(_with_alpha(color, 0.95 * min(1.0, own * 4)))
        p.drawPolygon([QPointF(0, -size), QPointF(size * 0.45, 0), QPointF(0, size), QPointF(-size * 0.45, 0)])
        p.setBrush(_with_alpha(QColor("white"), 0.7 * min(1.0, own * 4)))
        p.drawPolygon([QPointF(0, -size), QPointF(size * 0.45, 0), QPointF(0, 0)])
        p.restore()
    p.restore()


def paint_rays(p: QPainter, center: QPointF, radius: float, color: QColor, strength: float, turn: float,
               count: int = 12) -> None:
    """Soft beams behind the trophy, turned by `turn` degrees."""
    if strength <= 0:
        return
    g = QRadialGradient(center, radius)
    g.setColorAt(0, _with_alpha(color, 0.34 * strength))
    g.setColorAt(0.55, _with_alpha(color, 0.12 * strength))
    g.setColorAt(1, _with_alpha(color, 0))
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    for i in range(count):
        a, half = math.radians(turn + i * 360 / count), math.radians(4.5 + 3 * (i % 3))
        p.drawPolygon([center] + [center + QPointF(math.cos(a + s * half), math.sin(a + s * half)) * radius for s in (-1, 1)])
    p.restore()


def paint_motes(p: QPainter, center: QPointF, reach: float, color: QColor, t: float, strength: float, seed: int,
                count: int = 8) -> None:
    """A few points of light that rise slowly and never stop."""
    if strength <= 0:
        return
    rng = random.Random(seed)
    p.save()
    p.setPen(Qt.NoPen)
    for _ in range(count):
        x, life, start, size = rng.uniform(-1, 1), rng.uniform(4, 7), rng.uniform(0, 7), rng.uniform(1.2, 2.4)
        k = ((t + start) % life) / life
        p.setBrush(_with_alpha(color, 0.8 * strength * math.sin(math.pi * k)))
        p.drawEllipse(center + QPointF(x * reach + 8 * math.sin(t + start), reach * (0.6 - 1.1 * k)), size, size)
    p.restore()
