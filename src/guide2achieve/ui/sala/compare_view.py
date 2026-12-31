"""Trophy Room — Compare: totals, rarest achievements and games in common with another player."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QAbstractListModel, QModelIndex, QRect, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QListView, QPushButton, QStackedWidget, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from guide2achieve import strings
from guide2achieve.app.compare import RAREST, CompareFeed, Comparison, Target, parse_profile
from guide2achieve.app.feed_worker import FeedWorker
from guide2achieve.core.collection import profile_stats, rarest_varied
from guide2achieve.core.panel_model import format_date
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.services.library_db import AchRow, GameRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.cards import ACCENT, COVER_RATIO, MUTED, TEXT, Card, CardPage, Section, font
from guide2achieve.ui.sala.common import STYLE, shown_description, shown_name
from guide2achieve.ui.sala.hints import LEFT_RIGHT, UP_DOWN, Hint, confirm
from guide2achieve.ui.sala.spacewar import outside_action, outside_url
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.trophies import trophy_pixmap

THEIRS = QColor("#ffc46b")
WINNER = QColor("#a6e37a")
PROFILE_URL = "https://steamcommunity.com/profiles/{steamid}"
_MESSAGES = {"not_found": "CMP_NOT_FOUND", "self": "CMP_SELF", "profile_private": "CMP_PRIVATE",
             "invalid_key": "FR_KEY_INVALID"}
_FIELD_STYLE = ("QLineEdit { color: #eef0f6; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.18);"
                " border-radius: 6px; padding: 8px 10px; } QLineEdit:focus { border-color: #9fb4ff; }"
                "QPushButton { color: #eef0f6; background: rgba(159,180,255,0.22); border: none; border-radius: 6px;"
                " padding: 9px 18px; } QPushButton:hover { background: rgba(159,180,255,0.35); }")


def _count(unlocked: int, total: int) -> str:
    return f"{unlocked}/{total} · {unlocked * 100 // total}%" if total else ""


@dataclass(frozen=True)
class _Common:
    """A game both players have."""

    game: GameRow              # the player's own row
    theirs: int | None         # None = still reading or not visible
    hidden: bool = False

    @property
    def appid(self) -> int:
        return self.game.appid


@dataclass(frozen=True)
class _Rare:
    ach: AchRow
    mine: bool       # listed for being the player's
    both: bool
    known: bool      # the player may read it: not a hidden one they still lack

    @property
    def appid(self) -> int:
        return self.ach.appid


def _theirs_text(c: _Common, name: str) -> str:
    if c.hidden:
        return strings.CMP_NOT_VISIBLE.format(name=name)
    return strings.CMP_COUNT.format(name=name, count="…" if c.theirs is None else _count(c.theirs, c.game.total))


class _Versus(QWidget):
    """Totals of both players, one row each; the higher number of each column stands out."""

    ROW = 52
    HEAD = 46

    def __init__(self, view: "CompareBoard") -> None:
        super().__init__()
        self._v = view
        self.rows: list[tuple[str, str, list[int]]] = []  # (name, avatar url, numbers)
        self.setFixedHeight(self.HEAD + 2 * self.ROW + 8)

    @staticmethod
    def titles() -> list[tuple[Tier | None, str]]:
        return [(None, strings.CMP_LEVEL), (Tier.PLATINUM, strings.CMP_PLATINUM), (Tier.GOLD, strings.CMP_GOLD),
                (Tier.SILVER, strings.CMP_SILVER), (Tier.BRONZE, strings.CMP_BRONZE), (None, strings.CMP_TOTAL)]

    def set_rows(self, rows: list[tuple[str, str, list[int]]]) -> None:
        self.rows = rows
        self.setVisible(bool(rows))
        self.setAccessibleName(" · ".join(f"{name}: " + ", ".join(
            f"{t} {n}" for (_i, t), n in zip(self.titles(), numbers)) for name, _a, numbers in rows))
        self.update()

    def paintEvent(self, _e) -> None:  # noqa: N802
        if not self.rows:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 15))
        p.drawRoundedRect(QRectF(self.rect()), 10, 10)
        first = max(170, int(self.width() * 0.3))
        col = (self.width() - first - 12) // 6
        for i, (tier, title) in enumerate(self.titles()):
            r = QRect(first + i * col, 6, col, self.HEAD - 6)
            if tier is not None:
                p.drawPixmap(QRect(r.center().x() - 9, r.top() + 2, 18, 18), trophy_pixmap(tier, 36))
            Card._text(p, QRect(r.left(), r.top() + 20, r.width(), 18), title, font(12), MUTED, Qt.AlignHCenter)
        for j, (name, avatar, numbers) in enumerate(self.rows):
            y = self.HEAD + j * self.ROW
            p.setPen(QColor(255, 255, 255, 22))
            p.drawLine(12, y, self.width() - 12, y)
            self._v.paint_avatar(p, QRect(14, y + 8, 36, 36), avatar, name)
            Card._text(p, QRect(62, y, first - 70, self.ROW), name, font(14, QFont.DemiBold), ACCENT if j == 0 else THEIRS)
            for i, n in enumerate(numbers):
                best = n > self.rows[1 - j][2][i]
                Card._text(p, QRect(first + i * col, y, col, self.ROW), str(n),
                           font(17, QFont.Bold if best else QFont.Normal), WINNER if best else TEXT, Qt.AlignHCenter)
        p.end()


class _PickCard(Card):
    """Shown until someone is chosen: goes to the friends."""

    def key(self) -> str:
        return "pick"

    def action(self) -> str:
        return strings.NAV_CHOOSE_FRIEND

    def appid(self) -> int:
        return 0

    def activate(self) -> None:
        self._v.pick_friend.emit()

    def height_for(self, _width: int) -> int:
        return 72

    def texts(self) -> list[str]:
        return [strings.CMP_PICK + " →", strings.CMP_PICK_NOTE]

    def _draw(self, p: QPainter) -> None:
        title, note = self.texts()
        self._text(p, QRect(18, 12, self.width() - 36, 24), title, font(15, QFont.DemiBold), ACCENT)
        self._text(p, QRect(18, 38, self.width() - 36, 20), note, font(12), MUTED)


class _RareCard(Card):
    MIN_W = 290

    def key(self) -> str:
        return f"rare {self.item.mine} {self.item.appid} {self.item.ach.api_name}"

    def action(self) -> str:
        return self._v.game_action(self.item.appid)

    def activate(self) -> None:
        self._v.open_any(self.item.appid)

    def height_for(self, _width: int) -> int:
        return 78

    def texts(self) -> list[str]:
        r: _Rare = self.item
        who = strings.CMP_BOTH_HAVE if r.both else strings.CMP_ONLY_YOU if r.mine else strings.CMP_YOU_LACK
        return [r.ach.name if r.known else strings.SECRET_NAME, r.ach.game, who, format_percent(r.ach.percent)]

    def _draw(self, p: QPainter) -> None:
        r: _Rare = self.item
        name, game, who, pct = self.texts()
        self._icon(p, QRect(10, 15, 48, 48), r.ach)
        w = self.width() - 70 - 12
        self._text(p, QRect(70, 8, w - 60, 20), name, font(13, QFont.DemiBold), TEXT)
        self._text(p, QRect(70 + w - 56, 8, 56, 20), pct, font(12), rarity_color(r.ach.percent), Qt.AlignRight)
        self._text(p, QRect(70, 29, w, 18), game, font(12), MUTED)
        self._text(p, QRect(70, 49, w, 18), who, font(12), MUTED if r.both else ACCENT if r.mine else THEIRS)


class _CommonCard(Card):
    MIN_W = 205

    def key(self) -> str:
        return f"game {self.item.appid}"

    def action(self) -> str:
        return strings.NAV_COMPARE_GAME

    def activate(self) -> None:
        self._v.open_any(self.item.appid)

    def height_for(self, width: int) -> int:
        return int((width - 16) * COVER_RATIO) + 102

    def texts(self) -> list[str]:
        g = self.item.game
        return [g.name, strings.FR_YOU.format(count=_count(g.unlocked, g.total)),
                _theirs_text(self.item, self._v.their_name())]

    def _draw(self, p: QPainter) -> None:
        c: _Common = self.item
        name, mine, theirs = self.texts()
        w = self.width() - 16
        cover = QRect(8, 8, w, int(w * COVER_RATIO))
        self._cover(p, cover, c.appid, name)
        y = cover.bottom() + 6
        self._text(p, QRect(10, y, w - 4, 20), name, font(13, QFont.DemiBold), TEXT)
        for i, (text, n, color) in enumerate(((mine, c.game.unlocked, ACCENT), (theirs, c.theirs or 0, THEIRS))):
            top = y + 23 + i * 30
            self._text(p, QRect(10, top, w - 4, 16), text, font(12), TEXT if i == 0 else MUTED)
            track = QRect(10, top + 18, w - 4, 4)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 34))
            p.drawRoundedRect(track, 2, 2)
            if n:
                p.setBrush(color)
                p.drawRoundedRect(QRect(track.left(), track.top(), max(4, track.width() * n // c.game.total), 4), 2, 2)


class CompareBoard(CardPage):
    """Everything about the two players; one game opens in CompareView."""

    pick_friend = Signal()
    compare_game = Signal(int)
    submitted = Signal(str)

    def __init__(self, icons, covers, avatars, open_url: Callable[[str], None]) -> None:
        super().__init__(icons, covers)
        self.open_url = open_url
        self.scope_any = False
        self.reveal_all = False
        self.data: Comparison | None = None
        self.me: tuple[str, str] = ("", "")
        self.games: dict[int, GameRow] = {}
        self.achs: list[AchRow] = []
        self._mine: dict[tuple[int, str], AchRow] = {}
        self._avatars = IconLoader(avatars.temporary(), 96) if avatars is not None else None
        top = QWidget()
        lay = QVBoxLayout(top)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        row = QHBoxLayout()
        self.field = QLineEdit()
        self.field.setPlaceholderText(strings.CMP_PLACEHOLDER)
        self.button = QPushButton(strings.CMP_BUTTON)
        self.button.setFocusPolicy(Qt.NoFocus)
        self.button.setCursor(Qt.PointingHandCursor)
        for w in (self.field, self.button):
            w.setStyleSheet(_FIELD_STYLE)
        self.field.returnPressed.connect(self._submit)
        self.button.clicked.connect(self._submit)
        row.addWidget(self.field, 1)
        row.addWidget(self.button)
        lay.addLayout(row)
        self.message = QLabel(strings.CMP_INTRO)
        self.message.setTextFormat(Qt.PlainText)  # it carries another player's name
        self.message.setWordWrap(True)
        self.message.setStyleSheet("font-size: 15px; font-weight: 600;")
        note = QLabel(strings.CMP_NOTE)
        note.setWordWrap(True)
        note.setStyleSheet("color: #9aa4b8; font-size: 12px;")
        lay.addWidget(self.message)
        lay.addWidget(note)
        self.versus = _Versus(self)
        self.versus.hide()
        lay.addWidget(self.versus)
        self._build(top, {
            "pick": Section("", lambda: _PickCard(self), self),
            "mine": Section(strings.CMP_RAREST_MINE, lambda: _RareCard(self), self, "scope"),
            "theirs": Section(strings.CMP_RAREST_THEIRS, lambda: _RareCard(self), self, "scope"),
            "common": Section(strings.CMP_COMMON, lambda: _CommonCard(self), self),
        })
        self._sections["pick"].set_items(["pick"])
        self.see_all.connect(lambda _k: self.toggle_scope())
        if self._avatars is not None:
            self._avatars.ready.connect(lambda: (self._repaint_cards(), self.versus.update()))

    def _submit(self) -> None:
        if self.field.text().strip():
            self.submitted.emit(self.field.text())

    def paint_avatar(self, p: QPainter, r: QRect, url: str, name: str) -> None:
        clip = QPainterPath()
        clip.addEllipse(QRectF(r))
        pm = self._avatars.get(0, url) if self._avatars is not None else None
        if pm is None or pm.isNull():
            p.fillPath(clip, QColor("#1b2f6e"))
            Card._text(p, r, name[:1].upper(), font(16, QFont.Bold), TEXT, Qt.AlignHCenter)
            return
        p.save()
        p.setClipPath(clip)
        p.drawPixmap(r, pm)
        p.restore()

    # ---------- data ----------
    def their_name(self) -> str:
        return self.data.player.name if self.data else ""

    def set_library(self, me: tuple[str, str], games: list[GameRow], achs: list[AchRow]) -> None:
        self.me, self.games, self.achs = me, {g.appid: g for g in games if g.total}, achs
        self._mine = {(a.appid, a.api_name): a for a in achs}
        if self.data is not None:
            self.set_data(self.data)

    def clear(self, message: str) -> None:
        self.data = None
        self.nav_leave()
        self.message.setText(message)
        self.versus.set_rows([])
        for key in ("mine", "theirs", "common"):
            self._sections[key].set_items([])
        self._sections["pick"].set_items(["pick"])

    def common(self) -> list[_Common]:
        out = []
        for appid in self.data.owned & self.games.keys():
            g = self.games[appid]
            unlocks = self.data.unlocks.get(appid, ...)
            if unlocks is ...:  # never played: nothing unlocked. Played: not read yet
                out.append(_Common(g, None if self.data.loading else 0))
            else:
                out.append(_Common(g, sum(t is not None for t in (unlocks or {}).values()), unlocks is None))
        return sorted((c for c in out if c.game.unlocked or c.theirs or c.theirs is None or c.hidden),
                      key=lambda c: (not (c.game.unlocked and c.theirs), -(c.game.unlocked + (c.theirs or 0)) / c.game.total,
                                     c.game.name.casefold()))

    def _rare(self, mine: bool) -> list[_Rare]:
        d = self.data
        rows = self.achs if mine else [a for a in d.unlocked if a.appid in d.named]
        if not self.scope_any:
            rows = [a for a in rows if a.appid in d.owned and a.appid in self.games]
        out = []
        for a in rarest_varied(rows, RAREST):
            own = self._mine.get((a.appid, a.api_name))
            have = own is not None and own.unlocked_at is not None
            both = (d.unlocks.get(a.appid) or {}).get(a.api_name) is not None if mine else have
            out.append(_Rare(a, mine, both, mine or have or not a.hidden or self.reveal_all))
        return out

    def _numbers(self, games: list[GameRow]) -> list[int]:
        s = profile_stats(games)
        return [s.level, s.platinums, s.by_tier[Tier.GOLD], s.by_tier[Tier.SILVER], s.by_tier[Tier.BRONZE],
                sum(g.unlocked for g in games)]

    def set_data(self, d: Comparison) -> None:
        selected = self._selected.key() if self._selected is not None else None
        self.data = d
        name = d.player.name
        common = self.common()
        if d.loading:
            self.message.setText(strings.CMP_READING.format(name=name, done=d.done, total=d.total))
        else:
            self.message.setText(strings.CMP_READY_ONE.format(name=name) if len(common) == 1
                                 else strings.CMP_READY.format(name=name, n=len(common)))
        self.versus.set_rows([(self.me[0] or strings.CMP_YOU, self.me[1], self._numbers(list(self.games.values()))),
                              (name, d.player.avatar_url, self._numbers(list(d.games)))])
        self._sections["pick"].set_items([])
        self._sections["mine"].set_items(self._rare(True))
        self._sections["theirs"].set_items(self._rare(False))
        self._sections["common"].set_items(common)
        scope = strings.CMP_SCOPE_ANY if self.scope_any else strings.CMP_SCOPE_COMMON
        link = strings.CMP_SHOW_COMMON if self.scope_any else strings.CMP_SHOW_ANY
        for key, title in (("mine", strings.CMP_RAREST_MINE), ("theirs", strings.CMP_RAREST_THEIRS.format(name=name))):
            self._sections[key].set_title(f"{title} · {scope}", link)
        if selected is not None:
            self.keep_selection(selected)

    def toggle_scope(self) -> None:
        self.scope_any = not self.scope_any
        if self.data is not None:
            self.set_data(self.data)

    def set_reveal_all(self, on: bool) -> None:
        self.reveal_all = on
        if self.data is not None:
            self.set_data(self.data)

    # ---------- opening ----------
    def is_common(self, appid: int) -> bool:
        return self.data is not None and appid in self.data.owned and appid in self.games

    def game_action(self, appid: int) -> str:
        return strings.NAV_COMPARE_GAME if self.is_common(appid) else \
            strings.NAV_OPEN if appid in self.games else outside_action(appid)

    def open_any(self, appid: int) -> None:
        if self.is_common(appid):
            self.compare_game.emit(appid)
        elif appid in self.games:
            self.open_game.emit(appid)
        else:
            self.open_url(outside_url(appid))

    def nav_hints(self) -> list[Hint]:
        if self.data is None:
            return [confirm(strings.NAV_CHOOSE_FRIEND)]
        return [(UP_DOWN, strings.NAV_MOVE), confirm(self._selected.action() if self._selected else strings.NAV_COMPARE_GAME),
                ((NavAction.SORT,), strings.CMP_SHOW_COMMON if self.scope_any else strings.CMP_SHOW_ANY),
                ((NavAction.REVEAL_ALL,), strings.NAV_PROFILE)]

    def handle_nav(self, action: NavAction) -> bool:
        if self.data is not None and action is NavAction.SORT:
            self.toggle_scope()
            return True
        if self.data is not None and action is NavAction.REVEAL_ALL:
            self.open_url(PROFILE_URL.format(steamid=self.data.player.steamid))
            return True
        return super().handle_nav(action)


@dataclass(frozen=True)
class _Pair:
    ach: AchRow          # the player's own row
    theirs: int | None


class _PairModel(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[_Pair] = []

    def set_rows(self, rows: list[_Pair]) -> None:
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()

    def rowCount(self, _parent=QModelIndex()) -> int:  # noqa: N802
        return len(self.rows)

    def data(self, index, role=Qt.DisplayRole):
        return self.rows[index.row()] if role == Qt.UserRole else None


def _columns(width: int) -> dict[str, tuple[int, int]]:
    w = 130 if width >= 900 else 104
    right = width - 12
    out = {"percent": (right - 64, 64)}
    out["theirs"] = (right - 64 - 20 - w, w)
    out["mine"] = (right - 64 - 40 - 2 * w, w)
    out["name"] = (12, right - 64 - 60 - 2 * w - 12)
    return out


class _Titles(QWidget):
    def __init__(self, view: "GameCompare") -> None:
        super().__init__()
        self._v = view
        self.setFixedHeight(30)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        w = self._v.list.viewport().width()
        cols = _columns(w)
        bold = font(12, QFont.DemiBold)
        arrow = " ↓" if self._v.descending else " ↑"
        for col, title, color, align in (("name", strings.COL_ACHIEVEMENT, MUTED, Qt.AlignLeft),
                                         ("mine", strings.CMP_YOU, ACCENT, Qt.AlignLeft),
                                         ("theirs", self._v.their_name, THEIRS, Qt.AlignLeft),
                                         ("percent", strings.COL_PERCENT + arrow, MUTED, Qt.AlignRight)):
            x, cw = cols[col]
            extra = 14 if col == "percent" else 0
            Card._text(p, QRect(x - extra, 0, cw + extra, 30), title, bold, color, align)
        p.setPen(QColor(255, 255, 255, 50))
        p.drawLine(0, 29, w, 29)
        p.end()

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        if e.position().x() >= _columns(self._v.list.viewport().width())["percent"][0] - 14:
            self._v.reverse()


class _PairDelegate(QStyledItemDelegate):
    def __init__(self, view: "GameCompare") -> None:
        super().__init__(view)
        self._v = view

    def sizeHint(self, _option, _index) -> QSize:  # noqa: N802
        return QSize(0, 64)

    def paint(self, p: QPainter, option, index) -> None:
        pair: _Pair = index.data(Qt.UserRole)
        a, r = pair.ach, option.rect
        cols = {k: QRect(r.left() + x, r.top(), w, r.height()) for k, (x, w) in _columns(r.width()).items()}
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if index.row() == self._v.index and self._v.nav_focus:
            p.setPen(QPen(ACCENT, 1.5))
            p.setBrush(QColor(159, 180, 255, 38))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -2), 6, 6)
        else:
            p.setPen(QColor(255, 255, 255, 22))
            p.drawLine(r.left(), r.bottom(), r.right(), r.bottom())
        name = cols["name"]
        icon = QRect(name.left(), r.top() + 10, 44, 44)
        pm = self._v.icons.get(a.appid, a.icon if a.unlocked_at is not None or pair.theirs is not None else a.icon_gray)
        if pm is not None and not pm.isNull():
            p.drawPixmap(icon, pm)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 26))
            p.drawRoundedRect(icon, 5, 5)
        x, w = icon.right() + 13, name.right() - icon.right() - 13
        Card._text(p, QRect(x, r.top() + 11, w, 20), shown_name(a, self._v.revealed, self._v.reveal_all),
                   font(14, QFont.DemiBold), TEXT)
        Card._text(p, QRect(x, r.top() + 33, w, 18), shown_description(a, self._v.revealed, self._v.reveal_all),
                   font(12), MUTED)
        for key, when, color in (("mine", a.unlocked_at, ACCENT), ("theirs", pair.theirs, THEIRS)):
            have = when is not None
            Card._text(p, cols[key], f"✓ {format_date(when)}" if when else "✓" if have else "—", font(13),
                       color if have else QColor(255, 255, 255, 90))
        pct = format_percent(a.percent) if a.percent is not None else "—"
        Card._text(p, cols["percent"], pct, font(12), rarity_color(a.percent) if a.percent is not None else TEXT,
                   Qt.AlignRight)
        p.restore()


class GameCompare(QWidget):
    """One game, achievement by achievement."""

    back = Signal()
    open_game = Signal(int)

    def __init__(self, icons) -> None:
        super().__init__()
        self.setStyleSheet(STYLE)
        self.icons = IconLoader(icons, 44)
        self.appid = 0
        self.their_name = ""
        self.filt = 0
        self.descending = True
        self.index = 0
        self.nav_focus = True
        self.reveal_all = False
        self.revealed: set[tuple[int, str]] = set()
        self._all: list[_Pair] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 12)
        lay.setSpacing(8)
        self.title = QLabel()
        self.title.setTextFormat(Qt.PlainText)
        self.title.setStyleSheet("font-size: 20px; font-weight: 700;")
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setStyleSheet("color: #c3cadb; font-size: 13px;")
        self.tabs = QHBoxLayout()
        self.tabs.setSpacing(8)
        self._buttons = []
        for i in range(len(strings.CMP_FILTERS)):
            b = QPushButton()
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet("QPushButton { color: #c9d0e0; background: rgba(255,255,255,0.06); border: none; border-radius: 13px;"
                            " padding: 5px 14px; } QPushButton:hover { background: rgba(255,255,255,0.14); }"
                            "QPushButton:checked { color: #0a1228; background: #9fb4ff; font-weight: 600; }")
            b.clicked.connect(lambda _c=False, n=i: self.set_filter(n))
            self._buttons.append(b)
            self.tabs.addWidget(b)
        self.tabs.addStretch(1)
        self.empty = QLabel(strings.CMP_GAME_EMPTY)
        self.model = _PairModel()
        self.list = QListView()
        self.list.setModel(self.model)
        self.list.setItemDelegate(_PairDelegate(self))
        self.list.setVerticalScrollMode(QListView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setUniformItemSizes(True)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.viewport().setCursor(Qt.PointingHandCursor)
        self.list.clicked.connect(self._on_click)
        self.titles = _Titles(self)
        table = QVBoxLayout()
        table.setSpacing(0)
        table.addWidget(self.titles)
        table.addWidget(self.list, 1)
        for w in (self.title, self.summary):
            lay.addWidget(w)
        lay.addLayout(self.tabs)
        lay.addWidget(self.empty)
        lay.addLayout(table, 1)
        self.icons.ready.connect(self.list.viewport().update)

    def set_game(self, game: GameRow, their_name: str, achs: list[AchRow], unlocks: dict[str, int | None] | None,
                 theirs_text: str) -> None:
        if game.appid != self.appid:
            self.appid, self.filt, self.index = game.appid, 0, 0
        self.their_name = their_name
        self.title.setText(game.name)
        self.summary.setText(f"{strings.FR_YOU.format(count=_count(game.unlocked, game.total))}   ·   {theirs_text}")
        self._all = [_Pair(a, (unlocks or {}).get(a.api_name)) for a in achs]
        self._refresh()

    def _groups(self) -> list[list[_Pair]]:
        mine = lambda x: x.ach.unlocked_at is not None  # noqa: E731
        theirs = lambda x: x.theirs is not None  # noqa: E731
        return [self._all, [x for x in self._all if theirs(x) and not mine(x)],
                [x for x in self._all if mine(x) and not theirs(x)], [x for x in self._all if mine(x) and theirs(x)],
                [x for x in self._all if not mine(x) and not theirs(x)]]

    def _refresh(self) -> None:
        groups = self._groups()
        for i, (b, label, rows) in enumerate(zip(self._buttons, strings.CMP_FILTERS, groups)):
            name = self.their_name if len(self.their_name) <= 18 else self.their_name[:17] + "…"
            b.setText(f"{label.format(name=name)} ({len(rows)})".replace("&", "&&"))
            b.setChecked(i == self.filt)
        rows = sorted(groups[self.filt], key=lambda x: (x.ach.percent is None, (-1 if self.descending else 1) * (x.ach.percent or 0),
                                                        x.ach.name.casefold()))
        scroll = self.list.verticalScrollBar().value()
        self.model.set_rows(rows)
        self.list.verticalScrollBar().setValue(scroll)
        self.index = max(0, min(self.index, len(rows) - 1))
        self.empty.setVisible(not rows)
        self.titles.update()

    def set_filter(self, n: int) -> None:
        self.filt, self.index = n % len(self._buttons), 0
        self._refresh()
        self.list.scrollToTop()

    def reverse(self) -> None:
        self.descending = not self.descending
        self.index = 0
        self._refresh()
        self.list.scrollToTop()

    def set_reveal_all(self, on: bool) -> None:
        self.reveal_all = on
        self.list.viewport().update()

    def _on_click(self, idx) -> None:
        self.index = idx.row()
        self._confirm()

    def _confirm(self) -> None:
        """Shows a hidden achievement first; one already readable opens the game."""
        if not self.model.rows:
            return
        a = self.model.rows[self.index].ach
        if a.hidden and a.unlocked_at is None and not self.reveal_all and (a.appid, a.api_name) not in self.revealed:
            self.revealed.add((a.appid, a.api_name))
            self.list.viewport().update()
        else:
            self.open_game.emit(self.appid)

    def nav_hints(self) -> list[Hint]:
        return [(UP_DOWN, strings.NAV_MOVE), confirm(), (LEFT_RIGHT, strings.NAV_FILTER),
                ((NavAction.REVERSE,), strings.NAV_REVERSE)]

    def handle_nav(self, action: NavAction) -> bool:
        n = len(self.model.rows)
        if action is NavAction.BACK:
            self.back.emit()
        elif action in (NavAction.UP, NavAction.DOWN) and n:
            self.index = max(0, min(self.index + (-1 if action is NavAction.UP else 1), n - 1))
            self.list.scrollTo(self.model.index(self.index))
            self.list.viewport().update()
        elif action in (NavAction.LEFT, NavAction.RIGHT):
            self.set_filter(self.filt + (-1 if action is NavAction.LEFT else 1))
        elif action is NavAction.REVERSE:
            self.reverse()
        elif action is NavAction.CONFIRM:
            self._confirm()
        return True

    def focus(self, on: bool) -> None:
        self.nav_focus = on
        self.list.viewport().update()


class CompareView(QWidget):
    open_game = Signal(int)
    pick_friend = Signal()
    view_changed = Signal()  # a game was opened or closed

    def __init__(self, icons, covers, avatars, feed: Callable[[Target], CompareFeed | None],
                 open_url: Callable[[str], None] | None = None) -> None:
        super().__init__()
        self._make_feed = feed
        self._feed: CompareFeed | None = None
        self._target: Target | None = None
        self._finished = False
        self.board = CompareBoard(icons, covers, avatars, open_url or (lambda url: QDesktopServices.openUrl(QUrl(url))))
        self.game = GameCompare(icons)
        self._stack = QStackedWidget()
        self._stack.addWidget(self.board)
        self._stack.addWidget(self.game)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._stack)
        self.board.submitted.connect(self._on_submitted)
        self.board.pick_friend.connect(self.pick_friend)
        self.board.open_game.connect(self.open_game)
        self.board.compare_game.connect(self.show_game)
        self.game.open_game.connect(self.open_game)
        self.game.back.connect(lambda: self._stack.setCurrentWidget(self.board))
        self._stack.currentChanged.connect(lambda _i: self.view_changed.emit())
        self._worker = FeedWorker()
        self._worker.updated.connect(self._on_updated)
        self._worker.failed.connect(self._on_failed)

    # ---------- reading only while visible ----------
    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self._resume()

    def hideEvent(self, e) -> None:  # noqa: N802
        super().hideEvent(e)
        self.stop()

    def stop(self) -> None:
        self._worker.stop()

    def is_reading(self) -> bool:
        return self._worker.is_running()

    def _resume(self) -> None:
        if self._feed is not None and not self._finished:
            self._worker.start(self._feed)

    # ---------- choosing ----------
    def _on_submitted(self, text: str) -> None:
        target = parse_profile(text)
        if target is None:
            self.stop()
            self._feed = self._target = None
            self.board.clear(strings.CMP_BAD_INPUT)
        else:
            self.board.field.clear()
            self.compare(target)
        self.view_changed.emit()  # the keys go back from the field to the page

    def compare(self, target: Target) -> None:
        self._stack.setCurrentWidget(self.board)
        if target == self._target and self._feed is not None:
            self._resume()  # same person: goes on from what was already read
            return
        self.stop()
        self._feed, self._target, self._finished = self._make_feed(target), target, False
        self.board.clear(strings.CMP_LOADING if self._feed is not None else strings.CMP_NO_KEY)
        if self.isVisible():
            self._resume()

    # ---------- data ----------
    def set_library(self, name: str, avatar: str, games: list[GameRow], achs: list[AchRow]) -> None:
        self.board.set_library((name, avatar), games, achs)
        self._refresh_game()

    def set_reveal_all(self, on: bool) -> None:
        self.board.set_reveal_all(on)
        self.game.set_reveal_all(on)

    def _on_updated(self, d: Comparison) -> None:
        self._finished = not d.loading
        self.board.set_data(d)
        self._refresh_game()

    def _on_failed(self, kind: str) -> None:
        text = getattr(strings, _MESSAGES.get(kind, "FR_NETWORK"))
        if kind in _MESSAGES:  # final: choosing the same person again tries again
            self._feed = self._target = None
        if self.board.data is None:
            self.board.clear(text)
        else:
            self.board.message.setText(text)

    def showing_game(self) -> bool:
        return self._stack.currentWidget() is self.game

    def show_game(self, appid: int) -> None:
        self.game.appid = 0  # always from the first row, with every achievement
        self._fill_game(appid)
        self._stack.setCurrentWidget(self.game)

    def _refresh_game(self) -> None:
        if self.showing_game() and self.board.data is not None:
            self._fill_game(self.game.appid)

    def _fill_game(self, appid: int) -> None:
        entry = next((c for c in self.board.common() if c.appid == appid), None)
        if entry is None:
            return
        theirs = _theirs_text(entry, self.board.their_name())
        self.game.set_game(entry.game, self.board.their_name(), [a for a in self.board.achs if a.appid == appid],
                           self.board.data.unlocks.get(appid), theirs)

    # ---------- navigation ----------
    def focus_search(self) -> None:
        self._stack.setCurrentWidget(self.board)
        self.board.field.setFocus()

    def nav_enter(self) -> None:
        self.game.focus(True)
        self.board.nav_enter()

    def nav_leave(self) -> None:
        self.game.focus(False)
        self.board.nav_leave()

    def nav_hints(self) -> list[Hint]:
        return (self.game if self.showing_game() else self.board).nav_hints()

    def handle_nav(self, action: NavAction) -> bool:
        return (self.game if self.showing_game() else self.board).handle_nav(action)
