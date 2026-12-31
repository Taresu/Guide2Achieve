"""Spacewar (app 480): Valve's Steamworks example game, with no cover and no store page.

Other programs show up under this name when they use its app id. It gets a drawn cover, after the 1962 Spacewar!.
"""

from __future__ import annotations

import random

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF

from guide2achieve import strings

SPACEWAR = 480
ABOUT_URL = "https://partner.steamgames.com/doc/sdk/api/example"
STORE_URL = "https://store.steampowered.com/app/{appid}"
_GREEN = QColor("#8dffb0")


def outside_url(appid: int) -> str:
    """Where a game outside the library is shown."""
    return ABOUT_URL if appid == SPACEWAR else STORE_URL.format(appid=appid)


def outside_action(appid: int) -> str:
    return strings.NAV_SPACEWAR if appid == SPACEWAR else strings.NAV_STORE


def _ship(p: QPainter, x: float, y: float, angle: float, size: float, wedge: bool) -> None:
    p.save()
    p.translate(x, y)
    p.rotate(angle)
    p.scale(size, size)
    shape = [(1.6, 0), (-1, 0.7), (-0.6, 0), (-1, -0.7)] if wedge else [(1.9, 0), (-0.8, 0.28), (-1.3, 0.6), (-1.3, -0.6), (-0.8, -0.28)]
    p.drawPolygon(QPolygonF([QPointF(*pt) for pt in shape]))
    p.restore()


def draw_spacewar(p: QPainter, r: QRect, clip: QPainterPath) -> None:
    w, h = r.width(), r.height()
    p.save()
    p.setClipPath(clip)
    p.fillRect(r, QColor("#050b14"))
    p.translate(r.topLeft())
    stars = random.Random(1962)  # always the same sky
    p.setPen(Qt.NoPen)
    for _ in range(46):
        size = stars.choice((1.0, 1.0, 1.6))
        p.setBrush(QColor(141, 255, 176, stars.randint(50, 170)))
        p.drawEllipse(QRectF(stars.random() * w, stars.random() * h, size, size))
    unit = h / 9
    pen = QPen(_GREEN, max(1.0, h / 70), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    pen.setCosmetic(True)
    p.setPen(pen)
    cx, cy = w / 2, h / 2
    for dx, dy in ((1, 0), (0, 1), (0.7, 0.7), (0.7, -0.7)):  # the star in the middle, which pulls the ships
        p.drawLine(QPointF(cx - dx * unit * 0.6, cy - dy * unit * 0.6), QPointF(cx + dx * unit * 0.6, cy + dy * unit * 0.6))
    p.setBrush(QColor(141, 255, 176, 45))
    _ship(p, w * 0.22, h * 0.68, -28, unit, wedge=True)
    _ship(p, w * 0.78, h * 0.30, 152, unit, wedge=False)
    p.setPen(Qt.NoPen)
    p.setBrush(_GREEN)
    for t in (0.17, 0.25, 0.33):  # torpedoes from one ship towards the other
        x, y = w * (0.22 + t * 0.56), h * (0.68 - t * 0.38)
        p.drawEllipse(QPointF(x, y), unit * 0.13, unit * 0.13)
    p.restore()


def draw_spacewar_icon(p: QPainter, r: QRect, clip: QPainterPath) -> None:
    """The small square version: one ship and its torpedo."""
    size = r.width()
    p.save()
    p.fillPath(clip, QColor("#050b14"))
    p.setPen(QPen(QColor(141, 255, 176, 90), 1))
    p.setBrush(Qt.NoBrush)
    p.drawPath(clip)  # keeps the dark square visible on the dark card
    p.translate(r.topLeft())
    p.setPen(Qt.NoPen)
    p.setBrush(_GREEN)
    _ship(p, size * 0.42, size * 0.58, -45, size * 0.25, wedge=True)
    p.drawEllipse(QPointF(size * 0.80, size * 0.20), size * 0.07, size * 0.07)
    p.restore()
