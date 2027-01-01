"""Trophy Room sidebar: each page has its own icon and color."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate

MIN_W, MAX_W = 220, 340  # follows the longest title (languages and system fonts vary)
ROW_H = 46
ICON = 20


def _overview(p: QPainter) -> None:  # dashboard tiles
    for r in (QRectF(3, 3, 6, 8), QRectF(11.5, 3, 5.5, 4.5), QRectF(3, 13.5, 6, 3.5), QRectF(11.5, 10, 5.5, 7)):
        p.drawRoundedRect(r, 1.2, 1.2)


def _recent(p: QPainter) -> None:  # clock
    p.drawEllipse(QRectF(2.5, 2.5, 15, 15))
    p.drawPolyline(QPolygonF([QPointF(10, 5.8), QPointF(10, 10), QPointF(13, 12)]))


def _next(p: QPainter) -> None:  # target
    p.drawEllipse(QRectF(2.5, 2.5, 15, 15))
    p.drawEllipse(QRectF(6.5, 6.5, 7, 7))
    p.setBrush(p.pen().color())
    p.drawEllipse(QRectF(9.4, 9.4, 1.2, 1.2))


def _missing(p: QPainter) -> None:  # padlock
    p.drawRoundedRect(QRectF(4, 9, 12, 8.5), 1.8, 1.8)
    p.drawArc(QRectF(6.2, 2.5, 7.6, 9), 0, 180 * 16)
    p.drawLine(QPointF(6.2, 7), QPointF(6.2, 9))
    p.drawLine(QPointF(13.8, 7), QPointF(13.8, 9))
    p.drawLine(QPointF(10, 12), QPointF(10, 14.4))


def _games(p: QPainter) -> None:  # controller
    p.drawRoundedRect(QRectF(1.8, 5, 16.4, 10.5), 5, 5)
    p.drawLine(QPointF(6.8, 8.2), QPointF(6.8, 12.2))
    p.drawLine(QPointF(4.8, 10.2), QPointF(8.8, 10.2))
    p.setBrush(p.pen().color())
    p.drawEllipse(QRectF(11.4, 10.6, 1.2, 1.2))
    p.drawEllipse(QRectF(14, 8.4, 1.2, 1.2))


def _friends(p: QPainter) -> None:  # two people
    p.drawEllipse(QRectF(4.5, 3.5, 6, 6))
    p.drawArc(QRectF(1.8, 11.5, 11.4, 11), 0, 180 * 16)
    p.drawArc(QRectF(10.5, 4, 5.5, 5.5), -100 * 16, 215 * 16)
    p.drawArc(QRectF(9.5, 12, 9, 10), 0, 75 * 16)


def _compare(p: QPainter) -> None:  # scales
    p.drawLine(QPointF(10, 2.8), QPointF(10, 17))
    p.drawLine(QPointF(6.5, 17.2), QPointF(13.5, 17.2))
    p.drawLine(QPointF(3.8, 5.2), QPointF(16.2, 5.2))
    for x in (4.2, 15.8):
        p.drawPolyline(QPolygonF([QPointF(x - 2.6, 11), QPointF(x, 5.4), QPointF(x + 2.6, 11)]))
        p.drawArc(QRectF(x - 2.6, 8.4, 5.2, 5.2), 180 * 16, 180 * 16)


# in the order of strings.SALA_SECTIONS
PAGES = ((_overview, "#9fb4ff"), (_recent, "#6fdcc0"), (_next, "#ffc46b"), (_missing, "#cda4ff"), (_games, "#ff9d9d"),
         (_friends, "#a6e37a"), (_compare, "#7fd4ff"))


def _title_font(base: QFont, selected: bool) -> QFont:
    font = QFont(base)
    font.setPixelSize(14)
    font.setWeight(QFont.DemiBold if selected else QFont.Normal)
    return font


class _Delegate(QStyledItemDelegate):
    def sizeHint(self, _option, _index) -> QSize:  # noqa: N802
        return QSize(0, ROW_H)

    def paint(self, p: QPainter, option, index) -> None:
        draw, name = PAGES[index.row()]
        color = QColor(name)
        selected = bool(option.state & QStyle.State_Selected)
        hover = bool(option.state & QStyle.State_MouseOver)
        box = option.rect.adjusted(8, 2, -8, -2)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if selected and self.parent().nav_focus:  # the arrows are moving here
            p.setPen(QPen(color, 2))
        if selected or hover:
            tint = QColor(color) if selected else QColor(255, 255, 255)
            tint.setAlpha(38 if selected else 14)
            p.setBrush(tint)
            p.drawRoundedRect(box, 8, 8)
        p.setPen(Qt.NoPen)
        if selected:
            p.setBrush(color)
            p.drawRoundedRect(QRect(box.left(), box.top() + 9, 3, box.height() - 18), 1.5, 1.5)
        p.save()
        p.translate(box.left() + 12, box.center().y() - ICON / 2 + 0.5)
        p.setOpacity(1.0 if selected or hover else 0.75)
        p.setPen(QPen(color, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        draw(p)
        p.restore()
        font = _title_font(option.font, selected)
        p.setFont(font)
        p.setPen(QColor(238, 240, 246, 255 if selected or hover else 190))
        text = QRect(box.left() + 42, box.top(), box.width() - 46, box.height())
        p.drawText(text, Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(font).elidedText(index.data(Qt.DisplayRole), Qt.ElideRight, text.width()))
        p.restore()


class Sidebar(QListWidget):
    footer_clicked = Signal()

    def __init__(self, titles: list[str], footer: str = "") -> None:
        super().__init__()
        self.footer = footer  # the app's version; a click opens the About window
        self._footer_hover = False
        self.nav_focus = False
        for title in titles:
            item = QListWidgetItem(title)
            item.setToolTip(title)  # a large system font may cut the longest one
            self.addItem(item)
        widest = max(QFontMetrics(_title_font(self.font(), True)).horizontalAdvance(t) for t in titles)
        self.setFixedWidth(max(MIN_W, min(widest + 68, MAX_W)))
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.NoFocus)
        self.setItemDelegate(_Delegate(self))
        self.setStyleSheet("QListWidget { background: rgba(255,255,255,0.04); padding-top: 12px; border: none;"
                           " outline: none; }")

    def _footer_rect(self) -> QRect:
        """Empty when there is no room below the last page."""
        view = self.viewport().rect()
        box = QRect(8, view.bottom() - 37, view.width() - 16, 30)
        fits = self.footer and self.visualItemRect(self.item(self.count() - 1)).bottom() < box.top()
        return box if fits else QRect()

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        over = self._footer_rect().contains(e.position().toPoint())
        if over != self._footer_hover:
            self._footer_hover = over
            self.viewport().setCursor(Qt.PointingHandCursor if over else Qt.ArrowCursor)
            self.viewport().update()
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.LeftButton and self._footer_rect().contains(e.position().toPoint()):
            self.footer_clicked.emit()
        else:
            super().mouseReleaseEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._footer_hover = False
        self.viewport().update()
        super().leaveEvent(e)

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        box = self._footer_rect()
        if box.isEmpty():
            return
        p = QPainter(self.viewport())
        if self._footer_hover:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 14))
            p.drawRoundedRect(box, 8, 8)
        font = QFont(self.font())
        font.setPixelSize(12)
        p.setFont(font)
        p.setPen(QColor(238, 240, 246, 220 if self._footer_hover else 120))
        text = box.adjusted(12, 0, -8, 0)
        p.drawText(text, Qt.AlignLeft | Qt.AlignVCenter, QFontMetrics(font).elidedText(self.footer, Qt.ElideRight, text.width()))

    def set_nav_focus(self, on: bool) -> None:
        self.nav_focus = on
        self.viewport().update()
