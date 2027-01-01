"""Light effects of the trophy reveals. Each one depends only on its progress, so any frame can be redrawn."""

from __future__ import annotations

import math
import random
from functools import lru_cache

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


def sheen(pixmap: QPixmap, k: float) -> QPixmap:
    """A band of light that crosses the metal, and only the metal; `k` goes from 0 to 1."""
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
    return lit


def paint_blast(p: QPainter, card: QRectF, color: QColor, k: float, power: float = 1.0,
                seed: int = 11) -> None:
    """The card explodes: a white flash, a ring of light and sparks from its whole outline. `power` sizes it."""
    if not 0 < k < 1:
        return
    rng = random.Random(seed)
    out = 1 - (1 - k) ** 3
    p.save()
    white = max(0.0, 1 - k / (0.1 + 0.12 * power))
    if white > 0:
        grow = 10 * (1 - white)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 250, 235, round(255 * white)))
        p.drawRoundedRect(card.adjusted(-grow, -grow, grow, grow), 12 + grow, 12 + grow)
    d = 62 * out * power
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(_with_alpha(color, 0.7 * (1 - k) ** 2 * (0.5 + 0.5 * power)), 1 + 5 * (1 - k)))
    p.drawRoundedRect(card.adjusted(-d, -d, d, d), 12 + d, 12 + d)
    c = card.center()
    for _ in range(round(90 * power)):
        start = QPointF(rng.uniform(card.left(), card.right()), rng.uniform(card.top(), card.bottom()))
        away = QPointF((start.x() - c.x()) / (card.width() / 2), (start.y() - c.y()) / (card.height() / 2) * 1.2)
        size = math.hypot(away.x(), away.y()) or 1
        direction = away / size
        far = rng.uniform(30, 125) * out * (0.45 + 0.55 * power)
        at = start + direction * far + QPointF(0, 34 * k * k)  # gravity
        tone = QColor(255, 246, 214) if rng.random() < 0.35 else color
        p.setPen(QPen(_with_alpha(tone, (1 - k) ** 1.1), rng.uniform(1.2, 3.0), Qt.SolidLine, Qt.RoundCap))
        p.drawLine(at - direction * 9 * (1 - k), at)
    p.restore()


@lru_cache(maxsize=16)
def soft_light(rgb: int, size: int = 64) -> QPixmap:
    """One soft tongue of fire; many of them, added up, make the flames."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    c = QColor.fromRgb(rgb)
    g = QRadialGradient(QPointF(size / 2, size * 0.62), size / 2)
    for stop, alpha in ((0, 0.85), (0.35, 0.42), (0.7, 0.1), (1, 0)):
        g.setColorAt(stop, _with_alpha(c, alpha))
    q = QPainter(pm)
    q.setPen(Qt.NoPen)
    q.setBrush(g)
    q.drawEllipse(0, 0, size, size)
    q.end()
    return pm


@lru_cache(maxsize=4096)
def _dice(i: int, turn: int) -> tuple[float, ...]:
    """What chance decides about a tongue of fire; turn -1 is what stays the same all its lives."""
    rng = random.Random(i * 7919 + turn * 104729)
    return tuple(rng.random() for _ in range(4))


def paint_fire(p: QPainter, base: QRectF, colors: tuple[QColor, QColor, QColor], k: float, t: float,
               round_base: bool = False) -> None:
    """Flames rising from the outline of `base`: `colors` from the hot core to the tips, `k` their strength.

    Each tongue is born, sways upward, thins and dies, then is born elsewhere; all of it follows from `t`.
    """
    if k <= 0:
        return
    sprites = [soft_light(c.rgb()) for c in colors]
    span = 2 * (base.width() + base.height())
    count = round(span / 6.5)
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setCompositionMode(QPainter.CompositionMode_Plus)
    opacity = p.opacity()
    for i in range(count):
        speed, phase, _, _ = _dice(i, -1)
        life = t * (1.1 + speed) + phase
        age = life % 1
        where, side, tall, wide = _dice(i, int(life))
        if round_base:
            a = 2 * math.pi * where
            x = base.center().x() + math.cos(a) * base.width() * 0.36
            y = base.center().y() + math.sin(a) * base.height() * 0.36
        else:
            at = where * span
            if at < base.width():
                x, y = base.left() + at, base.top() + 5
            elif at < 2 * base.width():
                x, y = base.left() + at - base.width(), base.bottom() - 2
            else:
                x = base.left() + 2 if side < 0.5 else base.right() - 2
                y = base.top() + tall * base.height()
        height = (20 + 52 * k) * (0.5 + 0.65 * tall)
        sway = math.sin(t * 5.5 + x * 0.045) * 5 + math.sin(t * 9 + i) * 2.5
        size = (20 + 20 * k) * (1 - 0.72 * age) * (0.75 + 0.45 * wide)
        cx, cy = x + sway * age, y - height * age
        sprite = sprites[0 if age < 0.22 else 1 if age < 0.6 else 2]
        p.setOpacity(opacity * min(1.0, 0.3 + 0.75 * k) * min(1.0, age / 0.12) * (1 - age) ** 1.1)
        p.drawPixmap(QRectF(cx - size * 0.36, cy - size * 0.75, size * 0.72, size * 1.3), sprite, QRectF(sprite.rect()))
    p.restore()
