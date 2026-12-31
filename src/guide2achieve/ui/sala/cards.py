"""Trophy Room pages made of clickable cards: the cards, their sections and how the arrows move between them."""

from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from guide2achieve import strings
from guide2achieve.services.library_db import AchRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons
from guide2achieve.ui.sala.hints import UP_DOWN, Hint, confirm
from guide2achieve.ui.sala.spacewar import SPACEWAR, draw_spacewar
from guide2achieve.ui.scrollbar import SCROLLBAR_STYLE
from guide2achieve.ui.tier_bar import TIER_COLORS

GAP = 12
COVER_RATIO = 215 / 460
TEXT = QColor(238, 240, 246)
MUTED = QColor(255, 255, 255, 160)
ACCENT = QColor("#9fb4ff")


def font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


class Card(QWidget):
    """A clickable card: one click (or Confirm) opens its game."""

    clicked = Signal(int)

    def __init__(self, view: "CardPage") -> None:
        super().__init__()
        self._v = view
        self.item = None
        self.selected = False
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def set_item(self, item) -> None:
        self.item = item
        self.setAccessibleName(" · ".join(x for x in self.texts() if x))
        self.update()

    def appid(self) -> int:
        return self.item.appid

    def key(self) -> str:
        """Identifies the item, for keep_selection()."""
        return str(self.appid())

    def activate(self) -> None:
        self.clicked.emit(self.appid())

    def texts(self) -> list[str]:
        """What the card says, in reading order."""
        raise NotImplementedError

    def height_for(self, width: int) -> int:
        raise NotImplementedError

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.activate()

    def paintEvent(self, _e) -> None:  # noqa: N802
        if self.item is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(QPen(ACCENT, 2) if self.selected else Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 30 if self.underMouse() else 15))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        self._draw(p)
        p.end()

    @staticmethod
    def _text(p: QPainter, r: QRect, text: str, face: QFont, color: QColor, align=Qt.AlignLeft) -> None:
        p.setFont(face)
        p.setPen(color)
        p.drawText(r, align | Qt.AlignVCenter, QFontMetrics(face).elidedText(text, Qt.ElideRight, r.width()))

    @staticmethod
    def _bar(p: QPainter, r: QRect, fraction: float) -> None:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 34))
        p.drawRoundedRect(r, 3, 3)
        if fraction > 0:
            p.setBrush(ACCENT)
            p.drawRoundedRect(QRect(r.left(), r.top(), max(r.height(), int(r.width() * fraction)), r.height()), 3, 3)

    def _cover(self, p: QPainter, r: QRect, appid: int, name: str = "") -> None:
        """The game's cover; `name` stands in for it when Steam has none."""
        path = QPainterPath()
        path.addRoundedRect(QRectF(r), 6, 6)
        pm = self._v.covers.get(appid, "cover") if appid != SPACEWAR else None
        if appid == SPACEWAR:
            draw_spacewar(p, r, path)
            return
        if pm is None or pm.isNull():
            p.fillPath(path, QColor(27, 47, 110))
            self._text(p, r.adjusted(10, 0, -10, 0), name, font(14, QFont.DemiBold), MUTED, Qt.AlignHCenter)
            return
        p.save()
        p.setClipPath(path)
        p.drawPixmap(r, pm)
        p.restore()

    def _icon(self, p: QPainter, r: QRect, a: AchRow) -> None:
        pm = self._v.icons.get(a.appid, a.icon if a.unlocked_at is not None else a.icon_gray)
        if pm is not None and not pm.isNull():
            p.drawPixmap(r, pm)
            return
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(TIER_COLORS[a.tier][2]))
        p.drawRoundedRect(r, 5, 5)


class Section(QWidget):
    """Title, optional "See all" and a grid whose columns follow the width; hidden while empty."""

    def __init__(self, title: str, make, view: "CardPage", key: str = "") -> None:
        super().__init__()
        self._make = make
        self._view = view
        self._cards: list[Card] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QHBoxLayout()
        self._key = key
        self.label = QLabel(title)
        self.label.setTextFormat(Qt.PlainText)  # it may carry another player's name
        self.label.setStyleSheet("font-weight: 600;")
        self.label.setVisible(bool(title))
        head.addWidget(self.label)
        head.addStretch(1)
        self.link = QLabel()
        self.link.setTextFormat(Qt.RichText)
        self.set_title(title, f"{strings.OV_SEE_ALL} →")
        self.link.linkActivated.connect(view.see_all.emit)
        head.addWidget(self.link)
        lay.addLayout(head)
        self._grid = QWidget()
        lay.addWidget(self._grid)
        self.hide()

    def set_title(self, title: str, link: str) -> None:
        self.label.setText(title)
        self.link.setText(f'<a href="{self._key}" style="{LINK}">{link}</a>' if self._key else "")

    def set_items(self, items: list) -> None:
        while len(self._cards) < len(items):
            card = self._make()
            card.setParent(self._grid)
            card.clicked.connect(self._view.open_game.emit)
            card.show()
            self._cards.append(card)
        while len(self._cards) > len(items):
            card = self._cards.pop()
            card.hide()
            card.deleteLater()
        for card, item in zip(self._cards, items):
            card.set_item(item)
        self.setVisible(bool(items))
        self.arrange()

    def cards(self) -> list[Card]:
        return self._cards

    def columns(self) -> int:
        min_w = getattr(self._cards[0], "MIN_W", 0) if self._cards else 0
        if not min_w:
            return 1
        return next((n for n in (6, 3, 2) if (self.width() + GAP) // n - GAP >= min_w), 1)

    def rows(self) -> list[list[Card]]:
        n = self.columns()
        return [self._cards[i:i + n] for i in range(0, len(self._cards), n)]

    def arrange(self) -> None:
        if not self._cards:
            return
        n = self.columns()
        w = (self.width() + GAP) // n - GAP
        h = self._cards[0].height_for(w)
        for i, card in enumerate(self._cards):
            card.setGeometry((i % n) * (w + GAP), (i // n) * (h + GAP), w, h)
        self._grid.setFixedHeight(len(self.rows()) * (h + GAP) - GAP)

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self.arrange()


class CardPage(QWidget):
    see_all = Signal(str)
    open_game = Signal(int)

    def __init__(self, icons, covers) -> None:
        super().__init__()
        self.setStyleSheet(STYLE + "QScrollArea, #cardbody { background: transparent; border: none; }" + SCROLLBAR_STYLE)
        self.icons = IconLoader(icons, 48)
        self.covers = IconLoader(CoverIcons(covers), 460)
        self._sections: dict[str, Section] = {}
        self._selected: Card | None = None
        self._clock = QTimer(self)  # keeps "5 min ago" true while the page stays open
        self._clock.setInterval(30_000)
        self._clock.timeout.connect(self._repaint_cards)
        self._clock.start()
        self.icons.ready.connect(self._repaint_cards)
        self.covers.ready.connect(self._repaint_cards)

    def _build(self, top: QWidget, sections: dict[str, Section]) -> None:
        self._sections = sections
        body = QWidget()
        body.setObjectName("cardbody")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(24, 16, 24, 16)
        lay.setSpacing(18)
        lay.addWidget(top)
        for s in sections.values():
            lay.addWidget(s)
        lay.addStretch(1)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setFocusPolicy(Qt.NoFocus)  # the arrows move between cards
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setWidget(body)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._scroll)

    def _repaint_cards(self) -> None:
        for s in self._sections.values():
            for card in s.cards():
                card.update()

    def section(self, key: str) -> Section:
        return self._sections[key]

    # ---------- navigation ----------
    def _rows(self) -> list[list[Card]]:
        return [row for s in self._sections.values() for row in s.rows()]

    def selected_card(self) -> Card | None:
        return self._selected

    def _select(self, card: Card) -> None:
        if self._selected is not None:
            self._selected.selected = False
            self._selected.update()
        self._selected = card
        card.selected = True
        card.update()
        self._scroll.ensureWidgetVisible(card, 0, 40)
        if card in self._rows()[0]:
            self._scroll.verticalScrollBar().setValue(0)  # the profile has no card: show it with the first row

    def keep_selection(self, key: str) -> None:
        """After the cards changed: the highlight stays on the same item, not on the same place."""
        self.nav_leave()
        card = next((c for row in self._rows() for c in row if c.key() == key), None)
        if card is not None:
            self._selected = card
            card.selected = True
            card.update()

    def nav_enter(self) -> None:
        rows = self._rows()
        if rows and self._selected is None:
            self._select(rows[0][0])

    def nav_leave(self) -> None:
        if self._selected is not None:
            self._selected.selected = False
            self._selected.update()
            self._selected = None

    def nav_hints(self) -> list[Hint]:
        return [(UP_DOWN, strings.NAV_MOVE), confirm()]

    def handle_nav(self, action: NavAction) -> bool:
        """False: nothing to do here (the window then goes to the menu on ← or Back)."""
        rows = self._rows()
        if not rows or action is NavAction.BACK:
            return False
        if action is NavAction.CONFIRM:
            if self._selected is not None:
                self._selected.activate()
            return True
        if action not in (NavAction.LEFT, NavAction.RIGHT, NavAction.UP, NavAction.DOWN):
            return True
        if self._selected is None:
            self._select(rows[0][0])
            return True
        y = next(i for i, row in enumerate(rows) if self._selected in row)
        x = rows[y].index(self._selected)
        if action in (NavAction.LEFT, NavAction.RIGHT):
            if x == 0 and action is NavAction.LEFT:
                return False
            x += -1 if action is NavAction.LEFT else 1
            self._select(rows[y][max(0, min(x, len(rows[y]) - 1))])
            return True
        target = rows[max(0, min(y + (-1 if action is NavAction.UP else 1), len(rows) - 1))]
        center = self._selected.geometry().center().x()
        self._select(min(target, key=lambda c: abs(c.geometry().center().x() - center)))
        return True
