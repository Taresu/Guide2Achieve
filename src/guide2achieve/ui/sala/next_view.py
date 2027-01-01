"""Trophy Room — What to unlock next."""

from __future__ import annotations

from typing import Literal

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QStyle, QStyledItemDelegate,
    QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.core.collection import easiest_overall, next_by_game
from guide2achieve.core.tiers import format_percent
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.rarity import RarityCombo, populate_rarity_filter
from guide2achieve.core.progress import highlight_parts, progress_tip
from guide2achieve.ui.text_paint import rarity_color, bold_of, counter_fonts, counter_parts, draw_parts, parts_width
from guide2achieve.ui.sala.common import CoverIcons, LINK, STYLE, desc_visible, progress_text, secrets_link, shown_description, shown_name, stats_from_game
from guide2achieve.ui.sala.hints import LEFT_RIGHT, UP_DOWN, Hint, confirm
from guide2achieve.ui.tier_bar import TIER_COLORS, TierBar

Mode = Literal["game", "overall"]
COVER = QSize(120, 56)      # capa na linha "por jogo"
MINI_COVER = QSize(86, 40)  # capa pequena na linha "no geral"
ROW_H = 64
TEXT = QColor(238, 240, 246)
MUTED = QColor(255, 255, 255, 150)
ACH_ROLE = Qt.UserRole + 1


def _font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


class _GameRowWidget(QWidget):
    def __init__(self, title: str, subtitle: str, stats, on_hide) -> None:
        super().__init__()
        outer = QHBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(14)
        self.cover = QLabel()
        self.cover.setFixedSize(COVER)
        self.cover.setStyleSheet("background: #1b2f6e; border-radius: 4px;")
        outer.addWidget(self.cover, 0, Qt.AlignVCenter)
        body = QWidget()
        outer.addWidget(body, 1)
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        top = QHBoxLayout()
        t = QLabel(title)
        t.setTextFormat(Qt.PlainText)  # names come from Steam
        t.setStyleSheet("font-weight: bold;")
        hide = QPushButton("✕")
        hide.setFixedSize(28, 28)
        hide.setFocusPolicy(Qt.NoFocus)
        hide.setCursor(Qt.PointingHandCursor)
        hide.setToolTip(strings.NEXT_HIDE_TIP)
        hide.setStyleSheet("QPushButton { background: transparent; border: none; border-radius: 14px;"
                           " color: rgba(238,240,246,0.45); font-size: 14px; }"
                           "QPushButton:hover { background: rgba(255,255,255,0.10); color: #eef0f6; }")
        hide.clicked.connect(on_hide)
        top.addWidget(t, 1)
        top.addWidget(hide)
        lay.addLayout(top)
        if stats is not None:
            bar = TierBar()
            bar.set_stats(stats)
            lay.addWidget(bar)
        sub = QLabel(subtitle)
        sub.setTextFormat(Qt.PlainText)
        sub.setObjectName("subtitle")
        sub.setStyleSheet("color: rgba(255,255,255,0.65);")
        lay.addWidget(sub)

    def set_cover(self, pm: QPixmap) -> None:
        self.cover.setPixmap(pm.scaled(COVER, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                             .copy(QRect(0, 0, COVER.width(), COVER.height())))


class _OverallDelegate(QStyledItemDelegate):
    """Linha de "mais fáceis no geral": ícone · nome e descrição · capa e jogo · % na cor do troféu."""

    def __init__(self, view: "NextView") -> None:
        super().__init__(view)
        self._v = view

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return QSize(0, ROW_H) if index.data(ACH_ROLE) is not None else super().sizeHint(option, index)

    def paint(self, p: QPainter, option, index) -> None:
        a = index.data(ACH_ROLE)
        if a is None:
            super().paint(p, option, index)
            return
        r: QRect = option.rect.adjusted(2, 3, -2, -3)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if option.state & QStyle.State_Selected:
            p.setPen(QColor("#9fb4ff"))
            p.setBrush(QColor(159, 180, 255, 40))
            p.drawRoundedRect(r, 8, 8)
        elif option.state & QStyle.State_MouseOver:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 14))
            p.drawRoundedRect(r, 8, 8)
        if not option.state & QStyle.State_Selected:
            p.setPen(QColor(255, 255, 255, 22))  # same row separator as the achievement table
            p.drawLine(option.rect.left(), option.rect.bottom(), option.rect.right(), option.rect.bottom())
        icon = QRect(r.left() + 10, r.top() + (r.height() - 44) // 2, 44, 44)
        pm = self._v.icons.get(a.appid, a.icon_gray)
        if pm is not None and not pm.isNull():
            p.drawPixmap(icon, pm)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TIER_COLORS[a.tier][2]))
            p.drawRoundedRect(icon, 4, 4)
        pct_w, game_w = 145, 300
        right = r.right() - 12
        pct_rect = QRect(right - pct_w, r.top(), pct_w, r.height())
        game_rect = QRect(pct_rect.left() - game_w - 16, r.top(), game_w, r.height())
        x = icon.right() + 14
        tw = max(40, game_rect.left() - 16 - x)
        f = _font(14, QFont.DemiBold)
        p.setFont(f)
        p.setPen(TEXT)
        counter = self._v.progress_text_for(a)
        cw = parts_width(counter_parts(counter), *counter_fonts()) + 12 if counter else 0
        p.drawText(QRect(x, r.top() + 10, tw - cw, 20), Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(f).elidedText(shown_name(a, self._v.revealed, self._v.reveal_all), Qt.ElideRight, tw - cw))
        if counter:
            draw_parts(p, QRect(x, r.top() + 10, tw, 20), counter_parts(counter), *counter_fonts(), align_right=True)
        desc = self._v.description_for(a)
        f = _font(12)
        p.setFont(f)
        p.setPen(MUTED)
        parts = highlight_parts(desc) if desc == a.description else [(desc, False)]
        draw_parts(p, QRect(x, r.top() + 32, tw, 18), parts, f, bold_of(f))
        cover = QRect(game_rect.left(), r.top() + (r.height() - MINI_COVER.height()) // 2,
                      MINI_COVER.width(), MINI_COVER.height())
        cpm = self._v.covers.get(a.appid, "cover")
        if cpm is not None and not cpm.isNull():
            p.drawPixmap(cover, cpm.scaled(MINI_COVER, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                         .copy(QRect(0, 0, MINI_COVER.width(), MINI_COVER.height())))
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(27, 47, 110))
            p.drawRoundedRect(cover, 3, 3)
        gx = cover.right() + 10
        gw = game_rect.right() - gx
        p.setPen(MUTED)
        p.drawText(QRect(gx, r.top(), gw, r.height()), Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(f).elidedText(a.game, Qt.ElideRight, gw))
        f = _font(15, QFont.Bold)
        p.setFont(f)
        p.setPen(rarity_color(a.percent) if a.percent is not None else QColor(TIER_COLORS[a.tier][0]))
        pct = format_percent(a.percent) if a.percent is not None else "—"
        p.drawText(pct_rect.adjusted(0, -9, 0, -9), Qt.AlignRight | Qt.AlignVCenter, pct)
        p.setFont(_font(11))
        p.setPen(MUTED)
        tag = a.band.label if a.band else strings.RARITY_UNKNOWN
        p.drawText(pct_rect.adjusted(0, 10, 0, 10), Qt.AlignRight | Qt.AlignVCenter, tag)
        p.restore()


class NextView(QWidget):
    open_game = Signal(int)
    hide_game = Signal(int)
    reveal_all_changed = Signal(bool)

    def __init__(self, icons, covers) -> None:
        super().__init__()
        self.setStyleSheet(STYLE)
        self.icons = IconLoader(icons, 44)
        self.covers = IconLoader(CoverIcons(covers), 240)
        self._row_widgets: list[tuple[int, _GameRowWidget]] = []
        self.mode: Mode = "game"
        self.started_only = True
        self._games, self._achs, self._hidden = [], [], set()
        self._entries: list[tuple[int, str]] = []
        self._index = 0
        self.revealed: set[tuple[int, str]] = set()
        self.reveal_all = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 16, 24, 16)
        bar = QHBoxLayout()
        self._modes = QLabel()
        self._modes.setTextFormat(Qt.RichText)
        self._modes.linkActivated.connect(lambda m: self.set_mode(m))
        self._started = QCheckBox(strings.NEXT_STARTED_ONLY)
        self._started.setChecked(True)
        self._started.toggled.connect(self.set_started_only)
        bar.addWidget(self._modes)
        self._rarity = RarityCombo()
        populate_rarity_filter(self._rarity)
        self._rarity.currentIndexChanged.connect(self._rebuild)
        bar.addWidget(self._rarity)
        self._secrets = QLabel()
        self._secrets.setTextFormat(Qt.RichText)
        self._secrets.linkActivated.connect(self._on_secrets_link)
        bar.addStretch(1)
        bar.addWidget(self._secrets)
        bar.addSpacing(16)
        bar.addWidget(self._started)
        lay.addLayout(bar)
        rarity_help = QLabel(strings.RARITY_EXPLANATION)
        rarity_help.setWordWrap(True)
        rarity_help.setStyleSheet("color: #9aa4b8; font-size: 11px;")
        lay.addWidget(rarity_help)
        self._list = QListWidget()
        self._list.setIconSize(QSize(40, 40))
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # texto longo vira "…", sem rolar de lado
        self._list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self._list.setMouseTracking(True)
        self._list.setItemDelegate(_OverallDelegate(self))
        self._list.setFocusPolicy(Qt.NoFocus)  # the window handles the keys
        self._list.viewport().setCursor(Qt.PointingHandCursor)
        self._list.itemClicked.connect(self._on_item_clicked)
        self._list.currentRowChanged.connect(lambda r: setattr(self, "_index", max(0, r)))
        lay.addWidget(self._list, 1)
        self.icons.ready.connect(self._refresh_icons)
        self.covers.ready.connect(self._refresh_icons)

    def set_data(self, games, achs, hidden: set[int]) -> None:
        self._games, self._achs, self._hidden = games, achs, set(hidden)
        populate_rarity_filter(self._rarity, [a for a in achs if a.unlocked_at is None])
        self._index = 0
        self._rebuild()

    def description_for(self, a) -> str:
        return shown_description(a, self.revealed, self.reveal_all)

    @staticmethod
    def progress_text_for(a) -> str:
        return progress_text(a)

    def set_reveal_all(self, on: bool, notify: bool = False) -> None:
        self.reveal_all = bool(on)
        if notify:
            self.reveal_all_changed.emit(self.reveal_all)
        self._secrets.setText(secrets_link(self.reveal_all))
        self._rebuild()

    def _on_secrets_link(self, _href: str) -> None:
        self.set_reveal_all(not self.reveal_all, notify=True)

    def _on_item_clicked(self, item) -> None:
        a = item.data(ACH_ROLE)
        if a is not None and not desc_visible(a, self.revealed, self.reveal_all):  # a click reveals this one only
            self.revealed.add((a.appid, a.api_name))
            self._rebuild()
        else:
            self._confirm()

    def set_mode(self, mode: Mode) -> None:
        self.mode = mode
        self._index = 0
        self._rebuild()

    def set_started_only(self, on: bool) -> None:
        self.started_only = bool(on)
        if self._started.isChecked() != self.started_only:
            self._started.setChecked(self.started_only)
        self._index = 0
        self._rebuild()

    def items_text(self) -> list[str]:
        return [label for _appid, label in self._entries]

    def hide_game_at(self, row: int) -> None:
        if 0 <= row < len(self._entries):
            appid = self._entries[row][0]
            self._hidden.add(appid)
            self.hide_game.emit(appid)
            self._rebuild()

    def _rebuild(self) -> None:
        self._modes.setText("&nbsp;&nbsp;&nbsp;".join(
            f'<a href="{k}" style="{LINK}">{"<b style='color:#9fb4ff'>" + v + "</b>" if k == self.mode else v}</a>'
            for k, v in (("game", strings.NEXT_BY_GAME), ("overall", strings.NEXT_OVERALL))))
        self._started.setVisible(self.mode == "overall")
        self._secrets.setVisible(True)
        self._secrets.setText(secrets_link(self.reveal_all))
        self._list.clear()
        self._entries = []
        self._row_widgets = []
        rarity = self._rarity.currentData()
        achs = [a for a in self._achs if not rarity or (a.band.value if a.band else "unknown") == rarity]
        if self.mode == "game":
            for g, a in next_by_game(self._games, achs, self._hidden):
                name = shown_name(a, self.revealed, self.reveal_all)
                label = f"{g.name} · {name}"
                self._entries.append((g.appid, label))
                item = QListWidgetItem()
                item.setData(Qt.UserRole, (g.appid, ""))
                item.setToolTip(progress_tip(a.progress))
                sub = strings.NEXT_GAME_LINE.format(pct=int(g.percent), left=g.total - g.unlocked, name=name)
                sub += f" · {a.band.label if a.band else strings.RARITY_UNKNOWN}"
                sub += f" ({format_percent(a.percent)})" if a.percent is not None else ""
                counter = progress_text(a)
                sub += f" · {counter}" if counter else ""
                w = _GameRowWidget(g.name, sub, stats_from_game(g),
                                   lambda _c=False, i=len(self._entries) - 1: self.hide_game_at(i))
                item.setSizeHint(w.sizeHint())
                self._list.addItem(item)
                self._list.setItemWidget(item, w)
                self._row_widgets.append((g.appid, w))
        else:
            started = {g.appid for g in self._games if g.unlocked > 0}
            for a in easiest_overall(self._games, achs, self.started_only, self._hidden):
                label = f"{a.game} · {shown_name(a, self.revealed, self.reveal_all)}"
                self._entries.append((a.appid, label))
                item = QListWidgetItem()
                item.setData(Qt.UserRole, (a.appid, a.icon_gray))
                item.setData(ACH_ROLE, a)  # desenhada pelo _OverallDelegate
                item.setToolTip(progress_tip(a.progress))
                item.setSizeHint(QSize(0, ROW_H))
                self._list.addItem(item)
            del started
        if not self._entries:
            self._list.addItem(QListWidgetItem(strings.NEXT_EMPTY))
        else:
            self._list.setCurrentRow(min(self._index, len(self._entries) - 1))
        self._refresh_icons()

    def _refresh_icons(self) -> None:
        for appid, w in self._row_widgets:
            pm = self.covers.get(appid, "cover")
            if pm is not None and not pm.isNull():
                w.set_cover(pm)
        self._list.viewport().update()  # linhas "no geral": o delegate pede ícone e capa ao pintar

    def _confirm(self) -> None:
        if self._entries:
            self.open_game.emit(self._entries[self._index][0])

    def nav_enter(self) -> None:
        if self._entries:
            self._list.setCurrentRow(self._index)
            self._list.currentItem().setSelected(True)

    def nav_leave(self) -> None:
        self._list.clearSelection()

    def nav_hints(self) -> list[Hint]:
        extra = (((NavAction.REVEAL_ALL,), strings.NAV_HIDE) if self.mode == "game"
                 else ((NavAction.SORT,), strings.NAV_STARTED))
        return [(UP_DOWN, strings.NAV_MOVE), confirm(), (LEFT_RIGHT, strings.NAV_MODE), extra]

    def handle_nav(self, action: NavAction) -> bool:
        if action is NavAction.BACK:
            return False
        n = len(self._entries)
        if action is NavAction.UP and n:
            self._index = max(0, self._index - 1)
            self._list.setCurrentRow(self._index)
        elif action is NavAction.DOWN and n:
            self._index = min(n - 1, self._index + 1)
            self._list.setCurrentRow(self._index)
        elif action in (NavAction.LEFT, NavAction.RIGHT):
            self.set_mode("overall" if self.mode == "game" else "game")
        elif action is NavAction.SORT and self.mode == "overall":
            self.set_started_only(not self.started_only)
        elif action is NavAction.REVEAL_ALL and self.mode == "game":
            self.hide_game_at(self._index)
        elif action is NavAction.CONFIRM:
            self._confirm()
        return True
