"""Trophy Room — the trophies of one tier already won, separated by game."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QListView, QPushButton, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.core.collection import GameTrophies, TrophyOrder, trophies_by_game
from guide2achieve.core.panel_model import format_date
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.services.library_db import AchRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.cards import ACCENT, COVER_RATIO, MUTED, TEXT, font
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons
from guide2achieve.ui.sala.hints import LEFT_RIGHT, UP_DOWN, Hint, confirm
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.tier_bar import TIER_COLORS
from guide2achieve.ui.trophies import trophy_pixmap

TIERS = (Tier.GOLD, Tier.SILVER, Tier.BRONZE)
_ORDERS: list[TrophyOrder] = ["count", "name", "date"]
ROW = 56  # games and achievements alike: thousands of equal rows are laid out at once
COVER_H = 44
INDENT = 34


@dataclass(frozen=True)
class Item:
    group: GameTrophies
    ach: AchRow | None = None  # None: the game's own row

    def key(self) -> tuple[int, str]:
        return self.group.appid, self.ach.api_name if self.ach else ""


class _Model(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[Item] = []

    def set_items(self, items: list[Item]) -> None:
        self.beginResetModel()
        self.items = items
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.items)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        it = self.items[index.row()]
        if role == Qt.UserRole:
            return it
        if role in (Qt.DisplayRole, Qt.AccessibleTextRole):
            return it.ach.name if it.ach else f"{it.group.game} · {len(it.group.rows)}"
        return None


class _Delegate(QStyledItemDelegate):
    def __init__(self, view: "TrophiesView") -> None:
        super().__init__(view)
        self._v = view

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return QSize(200, ROW)

    def paint(self, p: QPainter, option, index) -> None:
        it: Item = index.data(Qt.UserRole)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = option.rect.adjusted(2 if it.ach is None else INDENT, 2, -10, -2)
        selected = self._v.nav_focus and index.row() == self._v.current_index()
        p.setPen(QPen(ACCENT, 2) if selected else Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 18 if it.ach is None else 6))
        p.drawRoundedRect(QRectF(r).adjusted(1, 1, -1, -1), 8, 8)
        (self._game if it.ach is None else self._ach)(p, r, it)
        p.restore()

    @staticmethod
    def _text(p: QPainter, r: QRect, text: str, face: QFont, color: QColor, align=Qt.AlignLeft) -> None:
        p.setFont(face)
        p.setPen(color)
        p.drawText(r, align | Qt.AlignVCenter, QFontMetrics(face).elidedText(text, Qt.ElideRight, r.width()))

    def _game(self, p: QPainter, r: QRect, it: Item) -> None:
        g = it.group
        self._text(p, QRect(r.left() + 10, r.top(), 18, r.height()), "▾" if self._v.is_open(g.appid) else "▸", font(14), MUTED)
        cover = QRect(r.left() + 32, r.top() + 4, int(COVER_H / COVER_RATIO), COVER_H)
        pm = self._v.covers.get(g.appid, "cover")
        if pm is not None and not pm.isNull():
            p.drawPixmap(cover, pm)
        else:
            p.fillRect(cover, QColor(27, 47, 110))
        face = font(15, QFont.DemiBold)
        number = str(len(g.rows))
        nw = QFontMetrics(face).horizontalAdvance(number) + 4
        self._text(p, QRect(r.right() - 14 - nw, r.top(), nw, r.height()), number, face, TEXT, Qt.AlignRight)
        cup = QRect(r.right() - 14 - nw - 28, r.top() + (r.height() - 22) // 2, 22, 22)
        p.drawPixmap(cup, trophy_pixmap(self._v.tier, 44))
        x = cover.right() + 16
        self._text(p, QRect(x, r.top(), cup.left() - 12 - x, r.height()), g.game, face, TEXT)

    def _ach(self, p: QPainter, r: QRect, it: Item) -> None:
        a = it.ach
        icon = QRect(r.left() + 8, r.top() + 6, 40, 40)
        pm = self._v.icons.get(a.appid, a.icon)
        if pm is not None and not pm.isNull():
            p.drawPixmap(icon, pm)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TIER_COLORS[a.tier][2]))
            p.drawRoundedRect(icon, 5, 5)
        right = QRect(r.right() - 14 - 200, r.top() + 6, 200, 20)
        if a.percent is not None:
            words = f"{format_percent(a.percent)} · {a.band.label}" if a.band else format_percent(a.percent)
            self._text(p, right, words, font(13), rarity_color(a.percent), Qt.AlignRight)
        else:
            self._text(p, right, strings.RARITY_UNKNOWN, font(13), MUTED, Qt.AlignRight)
        if a.unlocked_at:
            self._text(p, right.translated(0, 20), format_date(a.unlocked_at), font(12), MUTED, Qt.AlignRight)
        x = icon.right() + 14
        w = right.left() - 12 - x
        self._text(p, QRect(x, r.top() + 6, w, 20), a.name, font(14, QFont.DemiBold), TEXT)
        self._text(p, QRect(x, r.top() + 26, w, 18), a.description, font(12), MUTED)


class TrophiesView(QWidget):
    open_achievement = Signal(int, str)
    platinums_requested = Signal()
    back_requested = Signal()

    def __init__(self, icons, covers) -> None:
        super().__init__()
        self.icons = IconLoader(icons, 48)
        self.covers = IconLoader(CoverIcons(covers), 188)
        self.tier = Tier.GOLD
        self.order: TrophyOrder = "count"
        self.nav_focus = True  # False while the arrows move in the menu
        self._rows: list[AchRow] = []
        self._open: set[int] = set()
        self._groups: list[GameTrophies] = []
        self._index = 0
        self.setStyleSheet(
            STYLE + "QLineEdit { background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15);"
            " border-radius: 6px; padding: 6px 8px; }"
            "QPushButton { background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12);"
            " border-radius: 12px; padding: 6px 12px; font-size: 13px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.16); }"
            "QPushButton:checked { background: rgba(159,180,255,0.35); border-color: #9fb4ff; }")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 16, 24, 16)
        lay.setSpacing(10)
        head = QHBoxLayout()
        back = QPushButton(f"←  {strings.NAV_BACK}")
        back.setFocusPolicy(Qt.NoFocus)
        back.clicked.connect(self.back_requested.emit)
        self._title = QLabel()
        self._title.setTextFormat(Qt.PlainText)
        self._title.setFont(font(18, QFont.Bold))
        self._search = QLineEdit()
        self._search.setPlaceholderText(strings.PANEL_SEARCH)
        self._search.setMaximumWidth(320)
        self._search.textChanged.connect(self._on_search)
        head.addWidget(back)
        head.addSpacing(8)
        head.addWidget(self._title, 1)
        head.addWidget(self._search, 1)
        lay.addLayout(head)
        bar = QHBoxLayout()
        self._tabs: dict[Tier, QPushButton] = {}
        for tier in (Tier.PLATINUM, *TIERS):
            b = QPushButton(QIcon(trophy_pixmap(tier, 32)), tier.label)
            b.setFocusPolicy(Qt.NoFocus)
            b.setCheckable(tier is not Tier.PLATINUM)
            b.clicked.connect(lambda _c=False, t=tier: self._on_tab(t))
            bar.addWidget(b)
            self._tabs[tier] = b
        bar.addStretch(1)
        self._order_link = QLabel()
        self._order_link.setTextFormat(Qt.RichText)
        self._order_link.linkActivated.connect(lambda _h: self._next_order())
        bar.addWidget(self._order_link)
        lay.addLayout(bar)
        self._empty = QLabel(strings.TROPHIES_EMPTY)
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setStyleSheet("color: rgba(255,255,255,0.6); padding: 40px;")
        lay.addWidget(self._empty)
        self._model = _Model()
        self._list = QListView()
        self._list.setUniformItemSizes(True)
        self._list.setVerticalScrollMode(QListView.ScrollPerPixel)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._list.setFocusPolicy(Qt.NoFocus)  # the window handles the keys
        self._list.viewport().setCursor(Qt.PointingHandCursor)
        self._list.setModel(self._model)
        self._list.setItemDelegate(_Delegate(self))
        self._list.clicked.connect(lambda idx: self.click_at(idx.row()))
        lay.addWidget(self._list, 1)
        for loader in (self.icons, self.covers):
            loader.ready.connect(self._list.viewport().update)
        self._refresh()

    # ---------- data ----------
    def set_rows(self, rows: list[AchRow]) -> None:
        self._rows = rows
        self._refresh()

    def show_tier(self, tier: Tier) -> None:
        """Another tier starts from the top, with every game closed."""
        self.tier = tier
        self._open = set()
        self._index = 0
        if self._search.text():
            self._search.clear()
        self._refresh(keep=False)
        self._list.scrollToTop()

    def _refresh(self, keep: bool = True) -> None:
        items = self._model.items
        key = items[self._index].key() if keep and self._index < len(items) else None
        top = self._list.verticalScrollBar().value()
        self._groups = trophies_by_game(self._rows, self.tier, self.order, self._search.text())
        new = []
        for g in self._groups:
            new.append(Item(g))
            if self.is_open(g.appid):
                new.extend(Item(g, a) for a in g.rows)
        self._model.set_items(new)
        self._index = next((i for i, it in enumerate(new) if it.key() == key), min(self._index, max(0, len(new) - 1)))
        if keep:
            self._list.doItemsLayout()
            self._list.verticalScrollBar().setValue(top)
        n = sum(len(g.rows) for g in self._groups)
        self._title.setText(strings.TROPHIES_TITLE.format(tier=self.tier.label, n=n, games=len(self._groups)))
        for tier, b in self._tabs.items():
            b.setChecked(tier is self.tier)
        self._order_link.setText(f'<a href="order" style="{LINK}">'
                                 f'{strings.PANEL_SORT.format(label=strings.TROPHIES_ORDERS[self.order])}</a>')
        self._empty.setVisible(not new)
        self._list.setVisible(bool(new))

    def is_open(self, appid: int) -> bool:
        return appid in self._open or bool(self._search.text().strip())  # a search shows what it found

    def items(self) -> list[Item]:
        return self._model.items

    def current_index(self) -> int:
        return self._index

    def title_text(self) -> str:
        return self._title.text()

    def empty_visible(self) -> bool:
        return not self._empty.isHidden()

    def tab(self, tier: Tier) -> QPushButton:
        return self._tabs[tier]

    # ---------- actions ----------
    def _on_tab(self, tier: Tier) -> None:
        if tier is Tier.PLATINUM:
            self.platinums_requested.emit()
        else:
            self.show_tier(tier)

    def _on_search(self) -> None:
        self._index = 0
        self._refresh(keep=False)
        self._list.scrollToTop()

    def _next_order(self) -> None:
        self.order = _ORDERS[(_ORDERS.index(self.order) + 1) % len(_ORDERS)]
        self._index = 0
        self._refresh(keep=False)
        self._list.scrollToTop()

    def _fold_all(self) -> None:
        games = {g.appid for g in self._groups}
        self._open = set() if games <= self._open else games
        appid = self.items()[self._index].group.appid if self.items() else 0
        self._refresh()
        self._index = next((i for i, it in enumerate(self.items()) if it.key() == (appid, "")), 0)
        self._scroll()

    def click_at(self, i: int) -> None:
        if not 0 <= i < len(self.items()):
            return
        self._index = i
        it = self.items()[i]
        if it.ach is not None:
            self.open_achievement.emit(it.ach.appid, it.ach.api_name)
            return
        self._open ^= {it.group.appid}
        self._refresh()

    def _scroll(self) -> None:
        if self.items():
            self._list.scrollTo(self._model.index(self._index))
        self._list.viewport().update()

    def focus_search(self) -> None:
        self._search.setFocus()

    # ---------- navigation ----------
    def nav_enter(self) -> None:
        self.nav_focus = True
        self._list.viewport().update()

    def nav_leave(self) -> None:
        self.nav_focus = False
        self._list.viewport().update()

    def nav_hints(self) -> list[Hint]:
        return [(UP_DOWN, strings.NAV_MOVE), confirm(strings.NAV_FOLD_ONE), (LEFT_RIGHT, strings.NAV_TROPHY),
                ((NavAction.SORT,), strings.NAV_SORT), ((NavAction.REVEAL_ALL,), strings.NAV_FOLD)]

    def handle_nav(self, action: NavAction) -> bool:
        if action is NavAction.BACK:
            return False
        if action in (NavAction.UP, NavAction.DOWN):
            self._index = max(0, min(self._index + (1 if action is NavAction.DOWN else -1), len(self.items()) - 1))
            self._scroll()
        elif action in (NavAction.LEFT, NavAction.RIGHT):
            step = 1 if action is NavAction.RIGHT else -1
            self.show_tier(TIERS[(TIERS.index(self.tier) + step) % len(TIERS)])
        elif action is NavAction.CONFIRM:
            self.click_at(self._index)
        elif action is NavAction.SORT:
            self._next_order()
        elif action is NavAction.REVEAL_ALL:
            self._fold_all()
        return True
