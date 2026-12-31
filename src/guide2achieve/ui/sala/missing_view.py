"""Trophy Room — "All missing achievements"."""

from __future__ import annotations

from typing import Literal

from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListView, QPushButton, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.core.collection import BANDS, in_bands
from guide2achieve.core.panel_model import fold
from guide2achieve.core.tiers import format_percent
from guide2achieve.services.library_db import AchRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.rarity import RarityCombo, populate_rarity_filter
from guide2achieve.ui.scrollbar import SCROLLBAR_STYLE
from guide2achieve.core.progress import highlight_parts, progress_tip
from guide2achieve.ui.text_paint import (
    SECRET_INK, draw_secret_frame, draw_secret_mark, secret_font,
)
from guide2achieve.ui.text_paint import MarkClicks, rarity_color, bold_of, counter_fonts, counter_parts, draw_parts, parts_width
from guide2achieve.ui.sala.common import desc_visible, progress_text, secrets_link, shown_description, shown_name
from guide2achieve.ui.sala.hints import LEFT_RIGHT, UP_DOWN, Hint, confirm
from guide2achieve.ui.tier_bar import TIER_COLORS

Filt = Literal["pending", "all", "unlocked"]
SortKey = Literal["percent", "name", "game", "date"]
_SORTS: list[SortKey] = ["percent", "name", "game", "date"]
_FILTS: list[Filt] = ["pending", "all", "unlocked"]
TEXT = QColor(238, 240, 246)
MUTED = QColor(255, 255, 255, 150)
_LINK = "color:#eef0f6; text-decoration:none;"


def _font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def _desc_visible(a: AchRow) -> bool:
    return not a.hidden or a.unlocked_at is not None


class MissingModel(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self._all: list[AchRow] = []
        self._folded: list[str] = []
        self._view: list[AchRow] = []

    def set_rows(self, rows: list[AchRow]) -> None:
        self._all = list(rows)
        self._folded = [fold(a.name) + " " + (fold(a.description) if _desc_visible(a) else "") + " " + fold(a.game)
                        + " " + fold(a.band.label if a.band else strings.RARITY_UNKNOWN)
                        for a in self._all]

    def apply(self, filt: Filt, bands: set[str], query: str, sort: SortKey, descending: bool, rarity: str = "") -> None:
        q = fold(query)
        out = []
        for a, hay in zip(self._all, self._folded):
            done = a.unlocked_at is not None
            if (filt == "pending" and done) or (filt == "unlocked" and not done):
                continue
            if bands and not in_bands(a, bands):
                continue
            if rarity and (a.band.value if a.band else "unknown") != rarity:
                continue
            if q and q not in hay:
                continue
            out.append(a)
        if sort == "percent":
            known = sorted((a for a in out if a.percent is not None), key=lambda a: a.percent, reverse=descending)
            out = known + [a for a in out if a.percent is None]
        elif sort == "date":
            known = sorted((a for a in out if a.unlocked_at is not None), key=lambda a: a.unlocked_at, reverse=descending)
            out = known + [a for a in out if a.unlocked_at is None]
        else:
            key = (lambda a: fold(a.name)) if sort == "name" else (lambda a: (fold(a.game), fold(a.name)))
            out.sort(key=key, reverse=descending)
        self.beginResetModel()
        self._view = out
        self.endResetModel()

    def rows(self) -> list[AchRow]:
        return self._view

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._view)

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.UserRole and index.isValid():
            return self._view[index.row()]
        if role == Qt.ToolTipRole and index.isValid():
            return progress_tip(self._view[index.row()].progress) or None
        return None


class _Delegate(QStyledItemDelegate):
    def __init__(self, view: "MissingView") -> None:
        super().__init__(view)
        self._v = view

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return QSize(0, self._v.row_height())

    def paint(self, p: QPainter, option, index) -> None:
        a: AchRow = index.data(Qt.UserRole)
        r: QRect = option.rect
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        light, _b, dark = TIER_COLORS[a.tier]
        if index.row() == self._v.current_index() and self._v.nav_focus:
            c = QColor(dark)
            c.setAlpha(220)
            p.setPen(QColor(light))
            p.setBrush(c)
            p.drawRoundedRect(r.adjusted(3, 2, -3, -2), 6, 6)
        compact = self._v.mode == "compact"
        isz = 24 if compact else 44
        icon = QRect(r.left() + 10, r.top() + (r.height() - isz) // 2, isz, isz)
        done = a.unlocked_at is not None
        pm = self._v.icons.get(a.appid, a.icon if done else a.icon_gray)
        if pm is not None and not pm.isNull():
            p.drawPixmap(icon, pm)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(dark))
            p.drawRoundedRect(icon, 4, 4)
        concealed = not desc_visible(a, self._v.revealed, self._v.reveal_all)
        if concealed:  # secret still hidden: dashed outline and a ? over the icon
            draw_secret_mark(p, icon)
            draw_secret_frame(p, r.adjusted(3, 2, -3, -2))
        x = icon.right() + 10
        right_w = 290
        desc = self._v.description_for(a)
        name = shown_name(a, self._v.revealed, self._v.reveal_all)
        pct = format_percent(a.percent) if a.percent is not None else "—"
        if compact:
            cols = [(x, 0.32, name, TEXT, 13, QFont.DemiBold), (None, 0.40, desc, MUTED, 12, QFont.Normal)]
            width = r.right() - right_w - x
            cx = x
            for _x, frac, text, color, px, w in cols:
                cw = int(width * frac / 0.72)
                f = _font(px, w)
                p.setFont(f)
                p.setPen(color)
                parts = highlight_parts(text) if text is desc and desc == a.description else [(text, False)]
                draw_parts(p, QRect(cx, r.top(), cw - 8, r.height()), parts, f, bold_of(f))
                cx += cw
        else:
            w = r.right() - right_w - x
            f = _font(14, QFont.DemiBold)
            p.setFont(f)
            p.setPen(TEXT)
            counter = self._v.progress_text_for(a)
            cw = parts_width(counter_parts(counter), *counter_fonts()) + 28 if counter else 0
            p.drawText(QRect(x, r.top() + 8, w - cw, 20), Qt.AlignLeft | Qt.AlignVCenter,
                       QFontMetrics(f).elidedText(name, Qt.ElideRight, w - cw))
            drawn = []
            if counter:
                drawn = draw_parts(p, QRect(x, r.top() + 8, w - 16, 20), counter_parts(counter), *counter_fonts(),
                                   align_right=True)
            self._v.record_mark(index.row(), counter, drawn)
            f = secret_font(_font(12)) if concealed else _font(12)
            p.setFont(f)
            p.setPen(SECRET_INK if concealed else MUTED)
            parts = highlight_parts(desc) if desc == a.description else [(desc, False)]
            draw_parts(p, QRect(x, r.top() + 32, w, 18), parts, f, bold_of(f))
        f = _font(12)
        p.setFont(f)
        p.setPen(MUTED)
        game_rect = QRect(r.right() - right_w, r.top(), 125, r.height())
        p.drawText(game_rect, Qt.AlignVCenter | Qt.AlignLeft, QFontMetrics(f).elidedText(a.game, Qt.ElideRight, 120))
        tag = a.band.label if a.band else strings.RARITY_UNKNOWN
        p.drawText(QRect(r.right() - 162, r.top(), 94, r.height()), Qt.AlignVCenter | Qt.AlignRight,
                   QFontMetrics(f).elidedText(tag, Qt.ElideRight, 92))
        p.setPen(rarity_color(a.percent) if a.percent is not None else TEXT)
        p.drawText(QRect(r.right() - 66, r.top(), 56, r.height()), Qt.AlignVCenter | Qt.AlignRight, pct)
        p.restore()


class MissingView(MarkClicks, QWidget):
    open_game = Signal(int)
    reveal_all_changed = Signal(bool)

    def __init__(self, icons) -> None:
        super().__init__()
        self.icons = IconLoader(icons, 44)
        self.filt: Filt = "pending"
        self.bands: set[str] = set()
        self.sort: SortKey = "percent"
        self.descending = True
        self.mode: Literal["list", "compact"] = "list"
        self.query = ""
        self._index = 0
        self.nav_focus = True  # False while the arrows move in the menu
        self.revealed: set[tuple[int, str]] = set()
        self.reveal_all = False
        self._model = MissingModel()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        bar = QHBoxLayout()
        self._tabs = QLabel()
        self._sortl = QLabel()
        self._modes = QLabel()
        self._secrets = QLabel()
        for lbl in (self._tabs, self._sortl, self._modes, self._secrets):
            lbl.setTextFormat(Qt.RichText)
            lbl.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
            lbl.linkActivated.connect(self._on_link)
        self._count = QLabel()
        self._search = QLineEdit()
        self._rarity = RarityCombo()
        populate_rarity_filter(self._rarity)
        self._rarity.currentIndexChanged.connect(self._refresh)
        self._search.setPlaceholderText(strings.PANEL_SEARCH)
        self._search.textChanged.connect(self._on_search)
        bar.addWidget(self._tabs)
        bar.addStretch(1)
        bar.addWidget(self._sortl)
        bar.addSpacing(16)
        bar.addWidget(self._modes)
        bar.addSpacing(16)
        bar.addWidget(self._secrets)
        lay.addLayout(bar)
        chips = QGridLayout()
        self._chips: dict[str, QPushButton] = {}
        for i, (label, _lo, _hi) in enumerate(BANDS):
            b = QPushButton(strings.decimal(label))
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.toggled.connect(lambda on, lb=label: self._toggle_band(lb, on))
            chips.addWidget(b, i // 6, i % 6)
            self._chips[label] = b
        lay.addLayout(chips)
        top2 = QHBoxLayout()
        top2.addWidget(self._rarity)
        top2.addWidget(self._search, 1)
        top2.addWidget(self._count)
        lay.addLayout(top2)
        rarity_help = QLabel(strings.RARITY_EXPLANATION)
        rarity_help.setWordWrap(True)
        rarity_help.setStyleSheet("color: #9aa4b8; font-size: 11px;")
        lay.addWidget(rarity_help)
        self._list = QListView()
        self._list.setDragEnabled(False)
        self._list.setAcceptDrops(False)
        self._list.setDragDropMode(QListView.NoDragDrop)
        self._list.setModel(self._model)
        self._list.setItemDelegate(_Delegate(self))
        self._list.setUniformItemSizes(True)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._list.setFocusPolicy(Qt.NoFocus)  # the window handles the keys
        self._list.viewport().setCursor(Qt.PointingHandCursor)
        self._list.clicked.connect(self._on_click)
        lay.addWidget(self._list, 1)
        self.icons.ready.connect(self._list.viewport().update)
        self.setStyleSheet(
            "QLabel { color: #eef0f6; } QListView { background: transparent; border: none; }"
            "QLineEdit { color: #eef0f6; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15);"
            " border-radius: 6px; padding: 6px 8px; }"
            "QPushButton { color: #eef0f6; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12);"
            " border-radius: 12px; padding: 3px 8px; font-size: 12px; }"
            "QPushButton:checked { background: rgba(159,180,255,0.35); border-color: #9fb4ff; }" + SCROLLBAR_STYLE)
        self._refresh()

    # ---------- dados / estado ----------
    def set_rows(self, rows: list[AchRow]) -> None:
        self._model.set_rows(rows)
        populate_rarity_filter(self._rarity, rows)
        self._index = 0
        self._refresh()

    def set_mode(self, mode: Literal["list", "compact"]) -> None:
        self.mode = mode
        self._list.reset()
        self._refresh()

    def description_for(self, a: AchRow) -> str:
        return shown_description(a, self.revealed, self.reveal_all)

    @staticmethod
    def progress_text_for(a: AchRow) -> str:
        return progress_text(a)

    def set_reveal_all(self, on: bool, notify: bool = False) -> None:
        self.reveal_all = bool(on)
        if notify:
            self.reveal_all_changed.emit(self.reveal_all)
        self._refresh()

    def row_height(self) -> int:
        return 32 if self.mode == "compact" else 64

    def current_index(self) -> int:
        return self._index

    def _refresh(self) -> None:
        self._model.apply(self.filt, self.bands, self.query, self.sort, self.descending, self._rarity.currentData())
        n = len(self._model.rows())
        self._index = max(0, min(self._index, n - 1))
        self._tabs.setText("&nbsp;&nbsp;&nbsp;".join(
            f'<a href="filt:{k}" style="{_LINK}">{"<b style='color:#9fb4ff'>" + v + "</b>" if k == self.filt else v}</a>'
            for k, v in strings.MISSING_TABS.items()))
        arrow = "↓" if self.descending else "↑"
        self._sortl.setText(f'<a href="sort" style="{_LINK}">{strings.PANEL_SORT.format(label=strings.MISSING_SORTS[self.sort])}</a>'
                            f'&nbsp;<a href="dir" style="{_LINK}">{arrow}</a>')
        self._modes.setText("&nbsp;|&nbsp;".join(
            f'<a href="mode:{k}" style="{_LINK}">{"<b>" + v + "</b>" if k == self.mode else v}</a>'
            for k, v in strings.MISSING_MODES.items()))
        self._secrets.setText(secrets_link(self.reveal_all))
        self._count.setText(strings.MISSING_COUNT.format(n=n))
        if n:
            self._list.scrollTo(self._model.index(self._index))
        self._list.viewport().update()

    # ---------- interaction ----------
    def _on_link(self, href: str) -> None:
        if href.startswith("filt:"):
            self.filt = href.split(":", 1)[1]
            self._index = 0
        elif href == "sort":
            self.sort = _SORTS[(_SORTS.index(self.sort) + 1) % len(_SORTS)]
        elif href == "dir":
            self.descending = not self.descending
        elif href == "secrets":
            self.set_reveal_all(not self.reveal_all, notify=True)
            return
        elif href.startswith("mode:"):
            self.set_mode(href.split(":", 1)[1])
            return
        self._refresh()

    def _toggle_band(self, label: str, on: bool) -> None:
        (self.bands.add if on else self.bands.discard)(label)
        self._index = 0
        self._refresh()

    def _on_search(self, text: str) -> None:
        self.query = text
        self._index = 0
        self._refresh()

    def _on_click(self, idx) -> None:
        self.click_at(idx.row(), self._list.viewport().mapFromGlobal(QCursor.pos()))

    def click_at(self, i: int, pos) -> bool:
        """A click on row `i`; True when it hit the counter's `?` and showed the explanation."""
        rows = self._model.rows()
        if i < len(rows) and self.show_mark_tip(i, pos, progress_tip(rows[i].progress), self._list.viewport()):
            return True
        self._index = i
        a = self._model.rows()[self._index]
        if not desc_visible(a, self.revealed, self.reveal_all):  # a click reveals this one only
            self.revealed.add((a.appid, a.api_name))
        else:
            self._confirm()
        self._list.viewport().update()
        return False

    def _confirm(self) -> None:
        rows = self._model.rows()
        if rows:
            self.open_game.emit(rows[self._index].appid)

    def nav_enter(self) -> None:
        self.nav_focus = True
        self._list.viewport().update()

    def nav_leave(self) -> None:
        self.nav_focus = False
        self._list.viewport().update()

    def nav_hints(self) -> list[Hint]:
        return [(UP_DOWN, strings.NAV_MOVE), confirm(), (LEFT_RIGHT, strings.NAV_FILTER),
                ((NavAction.SORT,), strings.NAV_SORT), ((NavAction.REVERSE,), strings.NAV_REVERSE),
                ((NavAction.REVEAL_ALL,), strings.NAV_COMPACT)]

    def focus_search(self) -> None:
        self._search.setFocus()

    def handle_nav(self, action: NavAction) -> bool:
        if action is NavAction.BACK:
            return False
        n = len(self._model.rows())
        if action is NavAction.UP and n:
            self._index = max(0, self._index - 1)
        elif action is NavAction.DOWN and n:
            self._index = min(n - 1, self._index + 1)
        elif action in (NavAction.LEFT, NavAction.RIGHT):
            step = -1 if action is NavAction.LEFT else 1
            self.filt = _FILTS[(_FILTS.index(self.filt) + step) % len(_FILTS)]
            self._index = 0
        elif action is NavAction.SORT:
            self.sort = _SORTS[(_SORTS.index(self.sort) + 1) % len(_SORTS)]
        elif action is NavAction.REVERSE:
            self.descending = not self.descending
        elif action is NavAction.CONFIRM:
            self._confirm()
            return True
        elif action is NavAction.REVEAL_ALL:
            self.set_mode("compact" if self.mode == "list" else "list")
            return True
        self._refresh()
        return True
