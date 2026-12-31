"""Trophy Room — "All missing achievements"."""

from __future__ import annotations

from typing import Literal

from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListView, QPushButton, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.core.collection import BANDS, in_bands
from guide2achieve.core.panel_model import fold, format_date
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
from guide2achieve.ui.text_paint import MarkClicks, rarity_color, bold_of, counter_fonts, counter_parts, draw_parts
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


GAP = 20
MARGIN = 12
HEADER_H = 30
LINE = QColor(255, 255, 255, 22)
SELECTED = QColor(159, 180, 255, 38)
ACCENT = QColor("#9fb4ff")
_RIGHT = Qt.AlignRight | Qt.AlignVCenter
_LEFT = Qt.AlignLeft | Qt.AlignVCenter


def columns(width: int) -> dict[str, tuple[int, int]]:
    """Column -> (x, width), the same for the titles and every row; a narrow table drops the rarity name."""
    fixed = [("side", 150), ("game", 170), ("rarity", 110), ("percent", 64)]
    if width < 900:
        fixed = [("side", 130), ("game", 130), ("percent", 64)]
    out: dict[str, tuple[int, int]] = {}
    right = width - MARGIN
    for name, w in reversed(fixed):
        out[name] = (right - w, w)
        right -= w + GAP
    out["name"] = (MARGIN, right - MARGIN)
    return out


class _Titles(QWidget):
    """Column titles, aligned with the rows; a click sorts by that column."""

    def __init__(self, view: "MissingView") -> None:
        super().__init__()
        self._v = view
        self.setFixedHeight(HEADER_H)

    def _cells(self) -> list[tuple[str, str, str]]:  # (column, title, sort key or "")
        return [("name", strings.COL_ACHIEVEMENT, "name"), ("side", self._v.side_title(), ""),
                ("game", strings.COL_GAME, "game"), ("rarity", strings.COL_RARITY, "percent"),
                ("percent", strings.COL_PERCENT, "percent")]

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        cols = columns(self._v.table_width())
        font = _font(12, QFont.DemiBold)
        p.setFont(font)
        for col, title, key in self._cells():
            if col not in cols:
                continue
            x, w = cols[col]
            active = key == self._v.sort and col != "rarity" or (col == "side" and self._v.sort == "date")
            if active:
                title += " ↓" if self._v.descending else " ↑"
            p.setPen(ACCENT if active else MUTED)
            p.drawText(QRect(x - (10 if col == "percent" else 0), 0, w + (10 if col == "percent" else 0), HEADER_H),
                       _RIGHT if col == "percent" else _LEFT, title)
        p.setPen(QColor(255, 255, 255, 50))
        p.drawLine(0, HEADER_H - 1, self._v.table_width(), HEADER_H - 1)
        p.end()

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        cols = columns(self._v.table_width())
        x = e.position().x()
        for col, _title, key in self._cells():
            if key and col in cols and cols[col][0] <= x <= cols[col][0] + cols[col][1]:
                self._v.sort_by(key)
                return


class _Delegate(QStyledItemDelegate):
    def __init__(self, view: "MissingView") -> None:
        super().__init__(view)
        self._v = view

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return QSize(0, self._v.row_height())

    def paint(self, p: QPainter, option, index) -> None:
        a: AchRow = index.data(Qt.UserRole)
        r: QRect = option.rect
        compact = self._v.mode == "compact"
        concealed = not desc_visible(a, self._v.revealed, self._v.reveal_all)
        cols = {name: QRect(r.left() + x, r.top(), w, r.height()) for name, (x, w) in columns(r.width()).items()}
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if index.row() == self._v.current_index() and self._v.nav_focus:
            p.setPen(QPen(ACCENT, 1.5))
            p.setBrush(SELECTED)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -2), 6, 6)
        elif not concealed:  # a concealed row already has its own frame
            p.setPen(LINE)
            p.drawLine(r.left(), r.bottom(), r.right(), r.bottom())
        self._paint_name(p, cols["name"], a, compact, concealed)
        if concealed:
            draw_secret_frame(p, r.adjusted(3, 2, -3, -2))
        self._paint_side(p, cols["side"], a, index.row())
        f = _font(12)
        p.setFont(f)
        p.setPen(MUTED)
        fm = QFontMetrics(f)
        p.drawText(cols["game"], _LEFT, fm.elidedText(a.game, Qt.ElideRight, cols["game"].width()))
        if "rarity" in cols:
            tag = a.band.label if a.band else strings.RARITY_UNKNOWN
            p.drawText(cols["rarity"], _LEFT, fm.elidedText(tag, Qt.ElideRight, cols["rarity"].width()))
        p.setPen(rarity_color(a.percent) if a.percent is not None else TEXT)
        p.drawText(cols["percent"], _RIGHT, format_percent(a.percent) if a.percent is not None else "—")
        p.restore()

    def _paint_name(self, p: QPainter, r: QRect, a: AchRow, compact: bool, concealed: bool) -> None:
        size = 24 if compact else 44
        icon = QRect(r.left(), r.top() + (r.height() - size) // 2, size, size)
        pm = self._v.icons.get(a.appid, a.icon if a.unlocked_at is not None else a.icon_gray)
        if pm is not None and not pm.isNull():
            p.drawPixmap(icon, pm)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TIER_COLORS[a.tier][2]))
            p.drawRoundedRect(icon, 4, 4)
        if concealed:  # secret still hidden: a ? over the icon
            draw_secret_mark(p, icon)
        desc = self._v.description_for(a)
        parts = highlight_parts(desc) if desc == a.description else [(desc, False)]
        name = shown_name(a, self._v.revealed, self._v.reveal_all)
        x, w = icon.right() + 13, r.right() - icon.right() - 13
        nf = _font(13 if compact else 14, QFont.DemiBold)
        df = secret_font(_font(12)) if concealed else _font(12)
        if compact:
            nw = int(w * 0.42)
            name_r, desc_r = QRect(x, r.top(), nw - 12, r.height()), QRect(x + nw, r.top(), w - nw, r.height())
        else:
            name_r, desc_r = QRect(x, r.top() + 11, w, 20), QRect(x, r.top() + 33, w, 18)
        p.setFont(nf)
        p.setPen(TEXT)
        p.drawText(name_r, _LEFT, QFontMetrics(nf).elidedText(name, Qt.ElideRight, name_r.width()))
        p.setFont(df)
        p.setPen(SECRET_INK if concealed else MUTED)
        draw_parts(p, desc_r, parts, df, bold_of(df))

    def _paint_side(self, p: QPainter, r: QRect, a: AchRow, row: int) -> None:
        """Progress while locked, the date once unlocked."""
        counter = self._v.progress_text_for(a)
        drawn = []
        if counter:
            p.setPen(TEXT)
            drawn = draw_parts(p, r, counter_parts(counter), *counter_fonts())
        elif a.unlocked_at is not None:
            p.setFont(_font(12))
            p.setPen(TEXT)
            p.drawText(r, _LEFT, self._v.date_text_for(a))
        self._v.record_mark(row, counter, drawn)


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
        self._titles = _Titles(self)
        table = QVBoxLayout()
        table.setSpacing(0)
        table.addWidget(self._titles)
        table.addWidget(self._list, 1)
        lay.addLayout(table, 1)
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

    def date_text_for(self, a: AchRow) -> str:
        return format_date(a.unlocked_at or 0)

    def side_title(self) -> str:
        return {"pending": strings.COL_PROGRESS, "unlocked": strings.COL_UNLOCKED}.get(
            self.filt, strings.COL_PROGRESS_OR_DATE)

    def table_width(self) -> int:
        return self._list.viewport().width()

    def sort_by(self, key: SortKey) -> None:
        """A click on a column title; again on the same one reverses it."""
        if key == self.sort:
            self.descending = not self.descending
        else:
            self.sort, self.descending = key, key == "percent"
        self._refresh()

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
        self._titles.update()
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
