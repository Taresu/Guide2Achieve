"""Current game panel: focused window on top of the game."""

from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from html import escape

from PySide6.QtCore import (
    QAbstractListModel, QModelIndex, QPoint, QRect, QRectF, QSize, Qt, QTimer, QUrl, Signal,
)
from PySide6.QtGui import QColor, QCursor, QDesktopServices, QFont, QFontMetrics, QGuiApplication, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListView, QPushButton, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.app.seen_unlocks import SeenUnlocks
from guide2achieve.core.journey import is_complete
from guide2achieve.core.panel_model import (
    RECENT, RECENT_LIMIT, Filter, Sort, ViewItem, format_ago, format_unlock_date, is_desc_visible, is_descending,
    matches_rarity, panel_stats, view_items,
)
from guide2achieve.core.guides import guide_links
from guide2achieve.core.progress import Progress, can_count_by_hand, highlight_parts, progress_tip
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.rarity import RarityCombo, populate_rarity_filter
from guide2achieve.ui.scrollbar import SCROLLBAR_STYLE
from guide2achieve.ui.text_paint import (
    SECRET_INK, draw_secret_frame, draw_secret_mark, secret_font,
)
from guide2achieve.ui.text_paint import MarkClicks, bold_of, counter_fonts, rarity_color, counter_parts, desc_html, draw_parts, parts_width
from guide2achieve.ui.tier_bar import TIER_COLORS, TierBar
from guide2achieve.ui.trophies import tier_gradient, trophy_pixmap

WIDTH = 560
ROW_H = 68
SECTION_H = 40
BG = QColor(10, 18, 40, 250)  # almost opaque: the game doesn't "leak" behind the text
TEXT = QColor(238, 240, 246)
MUTED = QColor(255, 255, 255, 150)
NEW_BG = QColor("#9fb4ff")
NEW_INK = QColor(10, 18, 40)
_FILTERS = list(Filter)
_SORTS = list(Sort)


def _font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def section_text(it: ViewItem) -> str:
    if it.recent:
        return f"{'▸' if it.collapsed else '▾'}  {strings.RECENT_TITLE}"
    got, total = it.count or (0, 0)
    pct = got * 100 // total if total else 0
    arrow = "★" if it.tier is Tier.PLATINUM else ("▸" if it.collapsed else "▾")
    if it.tier is Tier.PLATINUM:
        return f"{arrow}  {it.tier.label}  ·  ▶ {strings.PLATINUM_REPLAY}"
    return f"{arrow}  {it.tier.label}  {got}/{total} ({pct}%)"


_LINK = "color:#eef0f6; text-decoration:none;"


def selection_color(it: ViewItem, selected: bool) -> QColor:
    """Background: section title almost transparent; solid background only on the focused item."""
    _a, _b, dark = TIER_COLORS[it.tier]
    c = QColor(dark)
    if selected:
        c.setAlpha(220)
    else:
        c.setAlpha(45 if it.kind == "section" else 0)
    return c


def focus_outline(it: ViewItem) -> QColor:
    """Focus outline in the medal's light color — unmistakable when navigating with a controller."""
    return QColor(TIER_COLORS[it.tier][0])


class _Model(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[ViewItem] = []
        self.counting = False  # the panel offers −1/+1 (main panel with a manual store)

    def set_items(self, items: list[ViewItem]) -> None:
        self.beginResetModel()
        self.items = items
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.items)

    def data(self, index, role=Qt.DisplayRole):
        if role == Qt.UserRole and index.isValid():
            return self.items[index.row()]
        if role == Qt.ToolTipRole and index.isValid():
            row = self.items[index.row()].row
            return (progress_tip(row.progress, self.counting) or None) if row is not None else None
        return None

    def refresh_api(self, api_name: str) -> None:
        for i, it in enumerate(self.items):
            if it.row and it.row.api_name == api_name:
                idx = self.index(i)
                self.dataChanged.emit(idx, idx)


class _Delegate(QStyledItemDelegate):
    def __init__(self, panel: "PanelWindow") -> None:
        super().__init__(panel)
        self._panel = panel

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        it: ViewItem = index.data(Qt.UserRole)
        return QSize(0, SECTION_H if it.kind == "section" else ROW_H)  # largura = a da view

    def paint(self, p: QPainter, option, index) -> None:
        it: ViewItem = index.data(Qt.UserRole)
        r: QRect = option.rect
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        selected = index.row() == self._panel.current_index()
        box = r.adjusted(4, 2, -4, -2)
        bg = selection_color(it, selected)
        p.setPen(QPen(focus_outline(it), 2) if selected else Qt.NoPen)
        p.setBrush(bg if bg.alpha() else Qt.NoBrush)
        if selected or bg.alpha():
            p.drawRoundedRect(QRectF(box).adjusted(1, 1, -1, -1), 8, 8)
        if it.kind == "section":  # thin strip in the medal's color on the left
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TIER_COLORS[it.tier][1]))
            p.drawRoundedRect(QRect(box.left() + 2, box.top() + 7, 3, box.height() - 14), 1, 1)
        if it.kind == "section":
            self._paint_section(p, r, it)
        else:
            self._paint_row(p, r, it, index.row())
        p.restore()

    def _paint_section(self, p: QPainter, r: QRect, it: ViewItem) -> None:
        p.drawPixmap(QRect(r.left() + 10, r.center().y() - 12, 24, 24), trophy_pixmap(it.tier, 48))
        p.setPen(TEXT)
        p.setFont(_font(14, QFont.DemiBold))
        p.drawText(r.adjusted(38, 0, -16, 0), Qt.AlignVCenter | Qt.AlignLeft, section_text(it))

    @staticmethod
    def _paint_new_badge(p: QPainter, x: int, y: int) -> int:
        """Pill before the name of an achievement not seen yet; returns its width."""
        font = _font(10, QFont.Bold)
        width = QFontMetrics(font).horizontalAdvance(strings.NEW_BADGE) + 12
        box = QRect(x, y, width, 17)
        p.setPen(Qt.NoPen)
        p.setBrush(NEW_BG)
        p.drawRoundedRect(box, 8, 8)
        p.setFont(font)
        p.setPen(NEW_INK)
        p.drawText(box, Qt.AlignCenter, strings.NEW_BADGE)
        return width

    def _paint_row(self, p: QPainter, r: QRect, it: ViewItem, i: int = -1) -> None:
        row = it.row
        done = row.unlocked_at is not None
        self._panel.record_mark(i, "", [])  # set again below when this row shows a ?
        icon = QRect(r.left() + 14, r.top() + (r.height() - 48) // 2, 48, 48)
        pm = self._panel.icon_pixmap(row.icon if done else row.icon_gray)
        if pm is not None and not pm.isNull():
            p.drawPixmap(icon, pm)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(tier_gradient(it.tier, icon))
            p.drawRoundedRect(icon, 6, 6)
            if not done:
                p.setBrush(QColor(0, 0, 0, 120))
                p.drawRoundedRect(icon, 6, 6)
        visible = is_desc_visible(row, self._panel.revealed, self._panel.reveal_all)
        if not visible:  # concealed secret: dashed outline and a ? over the icon
            draw_secret_mark(p, icon)
            draw_secret_frame(p, r.adjusted(4, 2, -4, -2))

        meta_font = _font(11)
        parts = [row.band.label if row.band else strings.RARITY_UNKNOWN,
                 format_percent(row.percent) if row.percent is not None else ""]
        rarity = " · ".join(x for x in parts if x)
        date = ""
        if done:
            date = format_ago(row.unlocked_at or 0, time.time()) if it.recent else format_unlock_date(row.unlocked_at or 0)
        counter = "" if done else self._panel.progress_label(row)
        cfont, cmark = counter_fonts()
        right_w = max(meta_column_width(QFontMetrics(meta_font), [rarity, date]),
                      parts_width(counter_parts(counter), cfont, cmark) + 30)
        x = icon.right() + 12
        text_w = r.right() - right_w - x
        name_font = _font(14, QFont.DemiBold)
        name_x, name_w = x, text_w
        if it.new:
            taken = self._paint_new_badge(p, x, r.top() + 11) + 8
            name_x, name_w = x + taken, text_w - taken
        p.setFont(name_font)
        p.setPen(TEXT if done else QColor(238, 240, 246, 210))
        p.drawText(QRect(name_x, r.top() + 10, name_w, 20), Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(name_font).elidedText(row.name if visible else strings.SECRET_NAME, Qt.ElideRight, name_w))
        desc_font = _font(12) if visible else secret_font(_font(12))
        p.setFont(desc_font)
        p.setPen(MUTED if visible else SECRET_INK)
        parts = highlight_parts(row.desc) if visible else [(strings.PANEL_SECRET, False)]
        draw_parts(p, QRect(x, r.top() + 32, text_w, 18), parts, desc_font, bold_of(desc_font))
        p.setPen(MUTED)

        rx = r.right() - right_w
        p.setFont(meta_font)
        pct_text = format_percent(row.percent) if row.percent is not None else ""
        label = rarity[: len(rarity) - len(pct_text)] if pct_text else rarity
        mrect = QRect(rx, r.top() + 10, right_w - 14, 18)
        if pct_text:
            pen = p.pen()
            p.setPen(rarity_color(row.percent))
            p.drawText(mrect, Qt.AlignRight | Qt.AlignVCenter, pct_text)
            p.setPen(pen)
            mrect = mrect.adjusted(0, 0, -QFontMetrics(meta_font).horizontalAdvance(pct_text), 0)
        p.drawText(mrect, Qt.AlignRight | Qt.AlignVCenter, label)
        if done:
            p.drawText(QRect(rx, r.top() + 32, right_w - 14, 18), Qt.AlignRight | Qt.AlignVCenter, date)
        elif counter:
            p.setPen(TEXT)
            drawn = draw_parts(p, QRect(rx, r.top() + 30, right_w - 14, 22), counter_parts(counter), cfont, cmark,
                               align_right=True)
            self._panel.record_mark(i, counter, drawn)
            frac = row.progress.fraction()
            if frac is not None:  # thin bar along the bottom of the row, in the tier's color
                track = QRect(x, r.bottom() - 5, r.right() - 14 - x, 3)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 28))
                p.drawRoundedRect(track, 1.5, 1.5)
                p.setBrush(QColor(TIER_COLORS[it.tier][0]))
                p.drawRoundedRect(QRect(track.left(), track.top(), int(track.width() * frac), 3), 1.5, 1.5)


def meta_column_width(metrics: QFontMetrics, texts: list[str], minimum: int = 130) -> int:
    """Width of a row's right column: fits its longest text (dates are longer in English)."""
    return max([minimum] + [metrics.horizontalAdvance(t) + 24 for t in texts if t])


class _DetailCard(QFrame):
    """Achievement details card with guide search shortcuts."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setAttribute(Qt.WA_StyledBackground, True)  # paint the background: the list doesn't show behind
        self.setStyleSheet(
            "QLabel { color: #eef0f6; background: transparent; }"
            "QPushButton { color: #eef0f6; background: rgba(255,255,255,0.08); border: 2px solid transparent;"
            " border-radius: 8px; padding: 8px 10px; font-size: 13px; }"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)
        top = QHBoxLayout()
        self.icon = QLabel()
        self.icon.setFixedSize(64, 64)
        self.title = QLabel()
        self.title.setTextFormat(Qt.PlainText)  # names come from Steam
        self.title.setFont(_font(16, QFont.Bold))
        self.title.setWordWrap(True)
        self.close_btn = QPushButton("✕")
        self.close_btn.setFocusPolicy(Qt.NoFocus)
        self.close_btn.setFixedSize(36, 36)
        self.close_btn.setToolTip(strings.CARD_CLOSE)
        self.close_btn.setStyleSheet("padding: 0; font-size: 18px;")
        top.addWidget(self.icon)
        top.addWidget(self.title, 1)
        top.addWidget(self.close_btn, 0, Qt.AlignTop)
        top.setSpacing(12)
        lay.addLayout(top)
        lay.addSpacing(2)
        self.meta = QLabel()
        self.meta.setTextFormat(Qt.RichText)  # the percentage in its rarity color
        self.meta.setFont(_font(12))
        self.desc = QLabel()
        self.desc.setTextFormat(Qt.RichText)  # the amount in bold
        self.desc.setWordWrap(True)
        self.desc.setFont(_font(13))
        how = QLabel(strings.CARD_HOW)
        how.setFont(_font(12, QFont.DemiBold))
        lay.addWidget(self.meta)
        rarity_help = QLabel(strings.RARITY_EXPLANATION)
        rarity_help.setWordWrap(True)
        rarity_help.setFont(_font(11))
        rarity_help.setStyleSheet("color: #9aa4b8;")
        lay.addWidget(rarity_help)
        lay.addWidget(self.desc)
        self.counter = QWidget()
        crow = QHBoxLayout(self.counter)
        crow.setContentsMargins(0, 4, 0, 0)
        crow.setSpacing(8)
        self.count_title = title = QLabel(strings.CARD_COUNT)
        title.setFont(_font(12, QFont.DemiBold))
        self.count_label = QLabel()
        self.count_label.setFont(_font(13))
        self.minus = QPushButton(strings.CARD_MINUS)
        self.plus = QPushButton(strings.CARD_PLUS)
        self.help_btn = QPushButton("?")  # why the counter shows "?": the text opens only on demand
        self.help_btn.setToolTip(strings.PROGRESS_UNKNOWN_HELP)
        self.help_btn.setFixedWidth(40)
        self.help_btn.hide()
        crow.addWidget(title)
        crow.addWidget(self.count_label, 1)
        for b in (self.minus, self.plus, self.help_btn):
            b.setFocusPolicy(Qt.NoFocus)
            if b is not self.help_btn:
                b.setMinimumWidth(56)
            crow.addWidget(b)
        self.counter.hide()
        lay.addWidget(self.counter)
        self.unknown_help = QLabel(strings.PROGRESS_UNKNOWN_HELP)
        self.unknown_help.setWordWrap(True)
        self.unknown_help.setFont(_font(11))
        self.unknown_help.setStyleSheet("color: #9aa4b8;")
        self.unknown_help.hide()
        lay.addWidget(self.unknown_help)
        lay.addSpacing(4)
        lay.addWidget(how)
        self.buttons: list[QPushButton] = []
        for _ in range(3):
            b = QPushButton()
            b.setFocusPolicy(Qt.NoFocus)
            self.buttons.append(b)
            lay.addWidget(b)
        self.buttons.append(self.close_btn)  # last in the card's navigation, drawn as ✕ in the top-right corner
        hint = QLabel(strings.CARD_HINT)
        hint.setFont(_font(11))
        lay.addWidget(hint)
        self.hide()

    def paintEvent(self, _e) -> None:  # noqa: N802 — opaque background: the list doesn't show behind
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 46), 1))
        p.setBrush(QColor(18, 26, 52))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        p.end()

    def highlight(self, index: int, color: QColor, active: list | None = None) -> None:
        """Outlines `active[index]` (the buttons the card currently navigates, in order)."""
        active = self.buttons if active is None else active
        for b in [self.minus, self.plus, self.help_btn, *self.buttons]:
            border = color.name() if active and b is active[index] else "transparent"
            extra = " padding: 0; font-size: 18px;" if b is self.close_btn else (
                " padding: 4px 0; font-size: 18px; font-weight: bold;" if b is self.help_btn else "")
            b.setStyleSheet(f"border: 2px solid {border};{extra}")


class PanelWindow(MarkClicks, QWidget):
    closed = Signal()
    reveal_all_changed = Signal(bool)
    back_requested = Signal()       # embedded mode: "back" (▶/Esc) asks the owner window to leave
    replay_requested = Signal(object)  # the PanelData of a finished game
    open_sala_requested = Signal()  # footer "Trophy Room" button
    _icon_ready = Signal(str, str)

    def __init__(self, icons, reveal_all: bool = False, reveal_ms: int = 5000, open_url=None,
                 embedded: bool = False, manual=None, seen: SeenUnlocks | None = None) -> None:
        self.embedded = embedded
        self._manual = manual  # ManualProgress: counts the player keeps by hand (None = no manual counting)
        self._seen = seen if seen is not None else SeenUnlocks()
        self._new_since: int | None = None  # what the player had seen when this game was put on screen
        self._card_counter = False
        self._card_help = False   # the card shows the "?" button (counter target from the description)
        self._help_api = ""       # achievement whose explanation was last shown
        if embedded:
            super().__init__(None)
        else:
            super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
            self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.StrongFocus)
        self._icons = icons
        self._pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="g2a-icon")
        self._pixmaps: dict[str, QPixmap | None] = {}
        self._icon_ready.connect(self._on_icon)
        self._data = None
        self.filter = Filter.ALL
        self.sort = Sort.DEFAULT
        self.query = ""
        self.collapsed: set[Tier | str] = set()
        self.revealed: set[str] = set()
        self.reveal_all = reveal_all
        self.reverse = False
        self._reveal_ms = reveal_ms
        self._open_url = open_url or (lambda url: QDesktopServices.openUrl(QUrl(url)))
        self.card_row = None
        self.card_index = 0
        self._card_links: list = []
        self._index = 0
        self._header = ""
        self._build_ui()
        self._clock = QTimer(self)  # keeps "5 min ago" true while the panel stays open
        self._clock.setInterval(30_000)
        self._clock.timeout.connect(self._list.viewport().update)
        self._clock.start()
        self._card = _DetailCard(self)
        for i, b in enumerate(self._card.buttons):
            b.clicked.connect(lambda _c=False, i=i: self._link_activate(i))
        self._card.minus.clicked.connect(lambda _c=False: self.step_manual(-1))
        self._card.plus.clicked.connect(lambda _c=False: self.step_manual(1))
        self._card.help_btn.clicked.connect(lambda _c=False: self.toggle_card_help())
        self._place()

    # ---------- construction ----------
    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 22, 12, 14)
        lay.setSpacing(8)
        self._title = QLabel()
        self._title.setTextFormat(Qt.PlainText)  # it carries the game's name
        self._title.setFont(_font(20, QFont.Bold))
        self._progress_text = QLabel()
        self._tier_bar = TierBar()
        self._tabs = QLabel()
        self._sort = QLabel()
        self._search = QLineEdit()
        self._rarity = RarityCombo()
        populate_rarity_filter(self._rarity)
        self._rarity.setFocusPolicy(Qt.NoFocus)
        self._rarity.currentIndexChanged.connect(self._rarity_changed)
        self._search.setPlaceholderText(strings.PANEL_SEARCH)
        self._search.setFocusPolicy(Qt.NoFocus)
        self._list = QListView()
        self._list.setFocusPolicy(Qt.NoFocus)
        self._list.setUniformItemSizes(False)
        self._list.setVerticalScrollMode(QListView.ScrollPerPixel)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._model = _Model()
        self._model.counting = self._manual is not None
        self._list.setModel(self._model)
        self._list.setItemDelegate(_Delegate(self))
        self._list.clicked.connect(self._on_click)
        for lbl in (self._tabs, self._sort):
            lbl.setTextFormat(Qt.RichText)
            lbl.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
            lbl.setFocusPolicy(Qt.NoFocus)
            lbl.linkActivated.connect(self._on_link)
        self._footer = QLabel(strings.PANEL_FOOTER + "\n" + strings.PANEL_FOOTER_2)
        self._footer.setFont(_font(11))
        self._sala_button = QPushButton(strings.OPEN_SALA)
        self._replay_button = QPushButton("▶  " + strings.PLATINUM_REPLAY)
        self._replay_button.setVisible(False)
        self._replay_button.clicked.connect(self._replay)
        for b in (self._sala_button, self._replay_button):
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet(
                "QPushButton { color: #eef0f6; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.18);"
                " border-radius: 8px; padding: 6px 10px; font-size: 13px; }")
        self._sala_button.clicked.connect(self.open_sala_requested.emit)
        self._sala_button.setVisible(False)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.addWidget(self._title, 1)
        self._close_button = QPushButton("✕")  # closing with the mouse, as Esc / the controller already do
        self._close_button.setFocusPolicy(Qt.NoFocus)
        self._close_button.setFixedSize(32, 32)
        self._close_button.setToolTip(strings.CARD_CLOSE)
        self._close_button.setStyleSheet(
            "QPushButton { color: #eef0f6; background: rgba(255,255,255,0.08); border: none;"
            " border-radius: 8px; font-size: 16px; padding: 0; }"
            "QPushButton:hover { background: rgba(255,255,255,0.18); }")
        self._close_button.clicked.connect(self.close_panel)
        self._close_button.setVisible(not self.embedded)  # the Trophy Room has its own way back
        head.addWidget(self._close_button, 0, Qt.AlignTop)
        lay.addLayout(head)
        rarity_help = QLabel(strings.RARITY_EXPLANATION)
        rarity_help.setWordWrap(True)
        rarity_help.setFont(_font(11))
        rarity_help.setStyleSheet("color: #9aa4b8;")
        for wdg in (self._progress_text, self._tier_bar, self._replay_button, self._tabs,
                    self._sort, self._rarity, rarity_help, self._search, self._list, self._sala_button, self._footer):
            lay.addWidget(wdg)
        if self.embedded:
            self._footer.hide()
        self.setStyleSheet(
            "QLabel { color: #eef0f6; background: transparent; }"
            "QLineEdit { color: #eef0f6; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15);"
            " border-radius: 6px; padding: 6px 8px; font-size: 13px; }"
            "QListView { background: transparent; border: none; }" + SCROLLBAR_STYLE
        )

    def sala_button_visible(self) -> bool:
        return not self._sala_button.isHidden()

    def _place(self) -> None:
        if self.embedded:
            return
        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.setFixedSize(WIDTH, geo.height())
        self.move(geo.right() + 1 - WIDTH, geo.top())

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), BG)
        p.end()

    # ---------- dados ----------
    def show_data(self, data) -> None:
        self._help_api = ""
        self._data = data
        populate_rarity_filter(self._rarity, data.rows)
        self.filter, self.sort, self.query, self.reverse = Filter.ALL, Sort.DEFAULT, "", False
        self.collapsed, self.revealed = set(), set()
        self.reveal_all = False  # hidden achievements always start concealed
        self.close_card()
        self._index = 0
        self._search.setText("")
        self._new_since = self._seen.last(data.appid)
        self._mark_seen()
        self._set_header(data)
        self._rebuild()

    def _mark_seen(self) -> None:
        if getattr(self._data, "stats_ok", True):
            self._seen.mark(self._data.appid, max((r.unlocked_at or 0 for r in self._data.rows), default=0))

    def data_appid(self) -> int | None:
        return self._data.appid if self._data is not None else None

    def update_data(self, data) -> None:
        """New values for the game on screen, keeping filter, sort, search, selection and the open card."""
        if (data is None or self._data is None or data.appid != self._data.appid
                or not getattr(data, "stats_ok", True)):
            return
        items = self._model.items
        selected = items[self._index] if items and self._index < len(items) else None
        top = self._list.indexAt(QPoint(4, 0)) if self._list.verticalScrollBar().value() > 0 else QModelIndex()
        anchor = items[top.row()] if top.isValid() else None  # what the player is reading, if scrolled down
        offset = self._list.visualRect(top).top() if anchor is not None else 0
        if self._new_since is None:  # first time this game is shown: only what unlocks from here on is new
            self._new_since = self._seen.last(data.appid)
        self._data = data
        if self.isVisible():
            self._mark_seen()
        populate_rarity_filter(self._rarity, data.rows)
        self._set_header(data)
        self._rebuild()
        if selected is not None and self._index > 0:  # keep the same item selected when rows move
            self._index = self._find(selected, self._index)
            self._scroll()
        self._list.doItemsLayout()
        if anchor is None:
            if self._index <= RECENT_LIMIT:
                self._list.scrollToTop()  # already at the top: a new unlock shows up right there
        elif (i := self._find(anchor, -1)) >= 0:
            bar = self._list.verticalScrollBar()
            bar.setValue(bar.value() + self._list.visualRect(self._model.index(i)).top() - offset)
        if self.card_row is not None:
            new = next((r for r in data.rows if r.api_name == self.card_row.api_name), None)
            if new is None:
                self.close_card()
                return
            buttons = self._card_buttons()
            focused = buttons[self.card_index] if self.card_index < len(buttons) else None
            self.open_card(new)
            now = self._card_buttons()
            if focused in now:  # same button keeps the focus; a vanished one falls back to the first guide
                self.card_index = now.index(focused)
            self._card.highlight(self.card_index, focus_outline(ViewItem("row", new.tier, row=new)),
                                 self._card_buttons())

    def _find(self, wanted: ViewItem, default: int) -> int:
        """Where an item from before an update is now; a row that left "recent" is found in its tier."""
        def key(it: ViewItem) -> tuple:
            if it.row is not None:
                return (it.recent, it.row.api_name)
            return (it.recent, None if it.recent else it.tier)

        keys = [key(it) for it in self._model.items]
        for k in (key(wanted), (False, key(wanted)[1])):
            if k in keys:
                return keys.index(k)
        return default

    def _set_header(self, data) -> None:
        rarity = self._rarity.currentData()
        stats = panel_stats([row for row in data.rows if matches_rarity(row, rarity)])
        title = data.game if (data.is_running or self.embedded) else strings.PANEL_LAST_GAME.format(game=data.game)
        progress = strings.PANEL_PROGRESS.format(unlocked=stats.unlocked, total=stats.total, pct=stats.percent)
        if rarity:
            progress = f"{self._rarity.currentText()} · {progress}"
        self._header = f"{title}\n{progress}"
        self._title.setText(title)
        self._progress_text.setText(progress)
        self._tier_bar.set_stats(stats)
        self._tier_bar.show()
        self._replay_button.setVisible(is_complete(data.rows))
        self._sala_button.setVisible(not self.embedded and not data.is_running)  # the Trophy Room is for outside games

    def show_message(self, text: str) -> None:
        self._data = None
        self._header = text
        self._title.setText(text)
        for wdg in (self._progress_text, self._tabs, self._sort):
            wdg.setText("")
        self._tier_bar.hide()
        self._replay_button.hide()
        self._sala_button.setVisible(not self.embedded)
        self._model.set_items([])
        self._index = 0

    def header_text(self) -> str:
        return self._header

    @staticmethod
    def progress_label(row) -> str:
        """`37/100`; a count the player keeps by hand carries a mark so it isn't mistaken for Steam's."""
        prog = row.progress
        if prog is None:
            return ""
        return f"{prog.text()} {strings.PROGRESS_MANUAL_MARK}" if prog.source == "manual" else prog.text()

    def items(self) -> list[ViewItem]:
        return self._model.items

    def current_index(self) -> int:
        return self._index

    def _rebuild(self) -> None:
        if self._data is None:
            return
        items = view_items(self._data.rows, self.filter, self.sort, self.query,
                           self.collapsed, self.revealed, self.reveal_all, self.reverse, self._rarity.currentData(),
                           recent=RECENT_LIMIT, new_since=self._new_since)
        self._model.set_items(items)
        self._index = max(0, min(self._index, len(items) - 1))
        self._tabs.setText("&nbsp;&nbsp;&nbsp;".join(
            f'<a href="filter:{f.name}" style="{_LINK}">{"<b>[" + f.label + "]</b>" if f is self.filter else f.label}</a>'
            for f in _FILTERS))
        arrow = "↓" if is_descending(self.sort, self.reverse) else "↑"
        self._sort.setText(
            f'<a href="sort" style="{_LINK}">{strings.PANEL_SORT.format(label=self.sort.label)}</a>'
            f'&nbsp;&nbsp;<a href="dir" style="{_LINK}">{arrow} {self._direction_word()}</a>')
        self._scroll()

    def _rarity_changed(self) -> None:
        self._index = 0
        if self._data is not None:
            self._set_header(self._data)
        self._rebuild()

    def _direction_word(self) -> str:
        return strings.SORT_DESC if is_descending(self.sort, self.reverse) else strings.SORT_ASC

    def sort_text(self) -> str:
        return f"{strings.PANEL_SORT.format(label=self.sort.label)} {self._direction_word()}"

    def _on_link(self, href: str) -> None:
        if href.startswith("filter:"):
            self.filter = Filter[href.split(":", 1)[1]]
            self._index = 0
            self._rebuild()
        elif href == "sort":
            self._cycle_sort()
        elif href == "dir":
            self._toggle_reverse()
        self.setFocus()

    def _toggle_reverse(self) -> None:
        self.reverse = not self.reverse
        self._rebuild()

    def _scroll(self) -> None:
        if self._index == 0:
            self._list.scrollToTop()
        elif self._model.items:
            self._list.scrollTo(self._model.index(self._index))
        self._list.viewport().update()

    # ---------- icons ----------
    def icon_pixmap(self, icon: str) -> QPixmap | None:
        if not icon or self._data is None:
            return None
        if icon not in self._pixmaps:
            self._pixmaps[icon] = None
            appid = self._data.appid
            self._pool.submit(self._load_icon, appid, icon)
        return self._pixmaps[icon]

    def _load_icon(self, appid: int, icon: str) -> None:
        try:
            path = self._icons.path_for(appid, icon)
        except Exception:
            path = None
        if path is not None:
            self._icon_ready.emit(icon, str(path))

    def _on_icon(self, icon: str, path: str) -> None:
        pm = QPixmap(path)
        if not pm.isNull():
            self._pixmaps[icon] = pm.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._list.viewport().update()
            if self.card_row is not None:
                self._show_card_icon()

    # ---------- abrir / fechar ----------
    def open(self) -> None:
        self.show_passive()
        self.activate()

    def show_passive(self) -> None:
        """Shows on top without taking focus from the game (it still needs to get the pause key)."""
        self._place()
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.show()
        self.raise_()
        QTimer.singleShot(0, self._scroll)  # after the window's real layout

    def activate(self) -> None:
        self.setAttribute(Qt.WA_ShowWithoutActivating, False)
        self.raise_()
        self.activateWindow()
        if sys.platform == "win32":
            from guide2achieve.ui.winfocus import force_foreground

            force_foreground(int(self.winId()))
        self.setFocus()

    def _back(self) -> None:
        if self.embedded:
            self.back_requested.emit()
        else:
            self.close_panel()

    def close_panel(self) -> None:
        self.card_row = None
        self._card.hide()
        self.hide()
        self.closed.emit()

    def toggle(self) -> None:
        self.close_panel() if self.isVisible() else self.open()

    # ---------- navigation ----------
    def _move(self, delta: int) -> None:
        if self._model.items:
            self._index = max(0, min(self._index + delta, len(self._model.items) - 1))
            self._scroll()

    def _cycle_filter(self, delta: int) -> None:
        self.filter = _FILTERS[(_FILTERS.index(self.filter) + delta) % len(_FILTERS)]
        self._index = 0
        self._rebuild()

    def _cycle_sort(self) -> None:
        self.sort = _SORTS[(_SORTS.index(self.sort) + 1) % len(_SORTS)]
        self._rebuild()

    def _toggle_reveal_all(self) -> None:
        self.reveal_all = not self.reveal_all
        self.reveal_all_changed.emit(self.reveal_all)
        self._rebuild()

    def _confirm(self) -> None:
        if not self._model.items:
            return
        it = self._model.items[self._index]
        if it.kind == "section":
            if it.recent:
                self.collapsed ^= {RECENT}
                self._rebuild()
            elif it.tier is not Tier.PLATINUM:
                self.collapsed ^= {it.tier}
                self._rebuild()
            else:
                self._replay()
        elif not is_desc_visible(it.row, self.revealed, self.reveal_all):
            api = it.row.api_name
            self.revealed.add(api)
            self._rebuild()
            QTimer.singleShot(self._reveal_ms, self, lambda: self._hide_again(api))  # dies with the window
        else:
            self.open_card(it.row)

    def _replay(self) -> None:
        if self._data is not None and is_complete(self._data.rows):
            self.replay_requested.emit(self._data)

    def _on_click(self, index) -> None:
        if not index.isValid():
            return
        self.click_at(index.row(), self._list.viewport().mapFromGlobal(QCursor.pos()))

    def click_at(self, i: int, pos) -> bool:
        """A click on row `i` at `pos` (viewport coordinates); True when it showed the `?` balloon."""
        row = self._model.items[i].row if i < len(self._model.items) else None
        if row is not None and self.show_mark_tip(i, pos, progress_tip(row.progress, self._manual is not None),
                                                  self._list.viewport()):
            return True
        self._index = i
        self._confirm()  # section: expand/collapse; concealed hidden achievement: reveal for a few seconds
        self._list.viewport().update()
        self.setFocus()
        return False

    def _hide_again(self, api: str) -> None:
        if api in self.revealed:
            self.revealed.discard(api)
            self._rebuild()

    def show_achievement(self, key: str) -> None:
        """Opens the details of an achievement, by its API name or the file name of a picture of it."""
        rows = self._data.rows if self._data is not None else []
        row = next((r for r in rows if key and key in (r.api_name, r.icon, r.icon_gray)), None)
        if row is None:
            return
        self._index = next((i for i, it in enumerate(self._model.items)
                            if it.row is not None and it.row.api_name == row.api_name), self._index)
        self._scroll()
        self.open_card(row)

    # ---------- details card ----------
    def open_card(self, row) -> None:
        if self._data is None:
            return
        self.card_row = row
        self.card_index = 0
        self._card_links = guide_links(self._data.appid, self._data.game, row.name)
        c = self._card
        done = row.unlocked_at is not None
        self._show_card_icon()
        c.title.setText(row.name)
        pct = (f'<span style="color:{rarity_color(row.percent).name()}">{format_percent(row.percent)}</span>'
               if row.percent is not None else "")
        parts = [escape(row.tier.label), escape(row.band.label) if row.band else "", pct,
                 escape(format_unlock_date(row.unlocked_at or 0)) if done else ""]
        c.meta.setText(" · ".join(x for x in parts if x))
        visible = is_desc_visible(row, self.revealed, self.reveal_all)
        c.desc.setText(desc_html(row.desc) if visible else escape(strings.PANEL_SECRET, quote=False))
        for b, link in zip(c.buttons, self._card_links):
            b.setText(link.label)
        c.buttons[-1].setText("✕")
        same = self._help_api == row.api_name
        self._card_counter = self._can_count(row)
        prog = row.progress
        self._card_help = (row.unlocked_at is None and prog is not None
                           and (prog.source == "unknown" or (self._card_counter and prog.from_desc)))
        tip = strings.PROGRESS_UNKNOWN_HELP if self._card_counter else strings.PROGRESS_UNKNOWN_HELP_NOCOUNT
        c.help_btn.setToolTip(tip)
        c.unknown_help.setText(tip)
        c.help_btn.setVisible(self._card_help)
        c.count_title.setText(strings.CARD_COUNT if self._card_counter else strings.CARD_TARGET)
        c.minus.setVisible(self._card_counter)
        c.plus.setVisible(self._card_counter)
        if not (same and self._card_help):
            c.unknown_help.hide()  # a reload keeps it open; another achievement starts closed
        self._help_api = row.api_name
        if self._card_prefix():
            self.card_index = len(self._card_prefix())  # first guide: ▼▼ never changes a count by surprise
        c.counter.setVisible(self._card_counter or self._card_help)  # a huge ?/target shows, read-only
        self._refresh_card_count(row)
        self._place_card()
        c.highlight(self.card_index, focus_outline(ViewItem("row", row.tier, row=row)), self._card_buttons())
        c.show()
        c.raise_()

    def _show_card_icon(self) -> None:
        row = self.card_row
        pm = self.icon_pixmap(row.icon if row.unlocked_at is not None else row.icon_gray)
        if pm is not None and not pm.isNull():
            self._card.icon.setPixmap(pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self._card.icon.setPixmap(trophy_pixmap(row.tier, 64))

    def _place_card(self) -> None:
        g = self._list.geometry()
        need = self._card.sizeHint().height()
        self._card.setGeometry(g.left() + 4, g.top() + 8, g.width() - 8, min(g.height() - 16, max(need, 400)))

    def close_card(self) -> None:
        self.card_row = None
        self._help_api = ""  # reopening starts with the explanation closed
        self._card.hide()
        self.setFocus()

    def card_counter_visible(self) -> bool:
        return self.card_row is not None and self._card_counter

    def _card_prefix(self) -> list:
        c = self._card
        return ([c.minus, c.plus] if self._card_counter else []) + ([c.help_btn] if self._card_help else [])

    def _card_buttons(self) -> list:
        return self._card_prefix() + self._card.buttons

    def toggle_card_help(self) -> None:
        if self.card_row is not None and self._card_help:
            self._card.unknown_help.setVisible(self._card.unknown_help.isHidden())
            self._place_card()

    def card_unknown_help_visible(self) -> bool:
        return self.card_row is not None and not self._card.unknown_help.isHidden()

    def _refresh_card_count(self, row) -> None:
        prog = row.progress
        text = prog.text() if prog is not None else "0"
        hint = "" if prog is not None and prog.source == "unknown" else f" · {strings.PROGRESS_MANUAL_HINT}"
        self._card.count_label.setText(text + hint)

    def _can_count(self, row) -> bool:
        return (self._manual is not None and self._data is not None and row is not None
                and row.unlocked_at is None
                and can_count_by_hand(row.progress))

    def step_manual(self, delta: int) -> None:
        """+1/-1 on the open card's achievement or, without a card, on the selected row."""
        if self.card_row is not None:
            row = self.card_row
        elif self._model.items and self._model.items[self._index].row is not None:
            row = self._model.items[self._index].row
        else:
            return
        if not self._can_count(row):
            return
        prog = row.progress
        target = prog.target if prog is not None else None
        from_desc = prog is not None and (prog.from_desc or prog.source == "unknown")
        count = self._manual.step(self._data.appid, row.api_name, delta, limit=target)
        if count == 0 and from_desc:
            new_prog = Progress(0, target, "unknown", from_desc=True)   # back to "?/target"
        elif count or target:
            new_prog = Progress(count, target, "manual", from_desc=from_desc)
        else:
            new_prog = None
        new = replace(row, progress=new_prog)
        self._data = replace(self._data, rows=[new if r.api_name == row.api_name else r for r in self._data.rows])
        self._rebuild()
        if self.card_row is not None:
            self.card_row = new
            self._refresh_card_count(new)

    def _card_activate(self, index: int) -> None:
        prefix = self._card_prefix()
        if index < len(prefix):
            b = prefix[index]
            if b is self._card.help_btn:
                self.toggle_card_help()
            else:
                self.step_manual(-1 if b is self._card.minus else 1)
            return
        self._link_activate(index - len(prefix))

    def _link_activate(self, index: int) -> None:
        if index < len(self._card_links):
            self._open_url(self._card_links[index].url)
        else:
            self.close_card()

    def _card_nav(self, action: NavAction) -> None:
        n = len(self._card_buttons())
        if action in (NavAction.LEFT, NavAction.UP, NavAction.PREV_TAB):
            self.card_index = (self.card_index - 1) % n
        elif action in (NavAction.RIGHT, NavAction.DOWN, NavAction.NEXT_TAB):
            self.card_index = (self.card_index + 1) % n
        elif action is NavAction.CONFIRM:
            self._card_activate(self.card_index)
            return
        elif action is NavAction.BACK:
            self.close_card()
            return
        row = self.card_row
        self._card.highlight(self.card_index, focus_outline(ViewItem("row", row.tier, row=row)), self._card_buttons())

    def handle_nav(self, action: NavAction) -> None:
        if self.card_row is not None:
            self._card_nav(action)
            return
        {
            NavAction.UP: lambda: self._move(-1),
            NavAction.DOWN: lambda: self._move(1),
            NavAction.LEFT: lambda: self._cycle_filter(-1),
            NavAction.PREV_TAB: lambda: self._cycle_filter(-1),
            NavAction.RIGHT: lambda: self._cycle_filter(1),
            NavAction.NEXT_TAB: lambda: self._cycle_filter(1),
            NavAction.CONFIRM: self._confirm,
            NavAction.BACK: self._back,
            NavAction.SORT: self._cycle_sort,
            NavAction.REVEAL_ALL: self._toggle_reveal_all,
            NavAction.REVERSE: self._toggle_reverse,
        }[action]()

    def _set_query(self, q: str) -> None:
        self.query = q
        self._search.setText(q)
        self._index = 0
        self._rebuild()

    def keyPressEvent(self, e) -> None:  # noqa: N802
        key = e.key()
        if self.card_row is not None:
            card_keys = {Qt.Key_Left: NavAction.LEFT, Qt.Key_Up: NavAction.UP, Qt.Key_Right: NavAction.RIGHT,
                         Qt.Key_Down: NavAction.DOWN, Qt.Key_Tab: NavAction.NEXT_TAB, Qt.Key_Backtab: NavAction.PREV_TAB,
                         Qt.Key_Return: NavAction.CONFIRM, Qt.Key_Enter: NavAction.CONFIRM,
                         Qt.Key_Escape: NavAction.BACK}
            if key in card_keys:
                self._card_nav(card_keys[key])
            return
        keymap = {
            Qt.Key_Up: NavAction.UP, Qt.Key_Down: NavAction.DOWN,
            Qt.Key_Return: NavAction.CONFIRM, Qt.Key_Enter: NavAction.CONFIRM,
            Qt.Key_Tab: NavAction.NEXT_TAB, Qt.Key_Backtab: NavAction.PREV_TAB,
            Qt.Key_F2: NavAction.REVERSE, Qt.Key_F3: NavAction.SORT, Qt.Key_F4: NavAction.REVEAL_ALL,
        }
        if self.embedded and e.modifiers() & Qt.ControlModifier:
            super().keyPressEvent(e)  # the Trophy Room's own shortcuts (switch page)
            return
        if self.embedded and key in (Qt.Key_Left, Qt.Key_Right):  # nothing to count here: same as the D-pad
            self.handle_nav(NavAction.LEFT if key == Qt.Key_Left else NavAction.RIGHT)
        elif key in (Qt.Key_Left, Qt.Key_Right) and not self.query:
            self.step_manual(1 if key == Qt.Key_Right else -1)  # keyboard-only shortcut; the D-pad keeps the filter
        elif key in keymap:
            self.handle_nav(keymap[key])
        elif key == Qt.Key_PageDown:
            self._move(8)
        elif key == Qt.Key_PageUp:
            self._move(-8)
        elif key == Qt.Key_Escape:
            if self.query:
                self._set_query("")
            else:
                self._back()
        elif key == Qt.Key_Backspace:
            if self.query:
                self._set_query(self.query[:-1])
        elif e.text() and e.text().isprintable():
            self._set_query(self.query + e.text())
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, _next: bool) -> bool:  # noqa: N802
        return False  # Tab switches the filter, not the focus


def _demo() -> None:  # manual visual check with real data
    from PySide6.QtWidgets import QApplication

    from guide2achieve.app.panel_data import load_panel_data, pick_appid
    from guide2achieve.app.settings import cache_dir
    from guide2achieve.services.icons import IconCache
    from guide2achieve.services.rarity import RarityCache
    from guide2achieve.steam.account import current_user, steam_language
    from guide2achieve.steam.paths import find_steam_root, stats_dir
    from guide2achieve.steam.running import current_game

    app = QApplication.instance() or QApplication([])
    root = find_steam_root()
    user = current_user(root)
    sdir = stats_dir(root)
    appid, running = pick_appid(sdir, user.account_id, current_game())
    data = load_panel_data(root, sdir, user.account_id, appid, running, RarityCache(cache_dir()), steam_language())
    w = PanelWindow(IconCache(cache_dir()))
    w.show_data(data)
    w.closed.connect(app.quit)
    w.open()
    app.exec()
