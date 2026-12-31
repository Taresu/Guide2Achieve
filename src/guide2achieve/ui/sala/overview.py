"""Trophy Room — Overview: profile, the game to continue, platinums within reach, recent and rare unlocks."""

from __future__ import annotations

import time
from datetime import datetime

from PySide6.QtCore import QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from guide2achieve import strings
from guide2achieve.core.collection import (
    CurrentGame, PlatinumReach, current_game, latest_unlocked, platinum_in_reach, profile_stats, rarest_varied,
    unlocked_since,
)
from guide2achieve.core.panel_model import format_ago
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.services.library_db import AchRow, GameRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons, shown_description, shown_name
from guide2achieve.ui.sala.hints import UP_DOWN, Hint, confirm
from guide2achieve.ui.scrollbar import SCROLLBAR_STYLE
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.tier_bar import TIER_COLORS
from guide2achieve.ui.trophies import trophy_pixmap

CARDS = 6  # per section: fills whole rows with 1, 2, 3 or 6 columns
RECENT_DAYS = 30
GAP = 12
COVER_RATIO = 215 / 460
TEXT = QColor(238, 240, 246)
MUTED = QColor(255, 255, 255, 160)
ACCENT = QColor("#9fb4ff")


def _font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def missing_text(n: int) -> str:
    return strings.OV_MISSING_ONE if n == 1 else strings.OV_MISSING.format(n=n)


def _count_text(g: GameRow) -> str:
    return f"{g.unlocked}/{g.total} · {int(g.percent)}%"


def _played_text(g: GameRow) -> str:
    if not g.last_played:
        return ""
    return strings.OV_PLAYED.format(date=datetime.fromtimestamp(g.last_played).strftime(strings.DATE_FORMAT))


class _Header(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(96)
        self.name = ""
        self.avatar: QPixmap | None = None
        self.stats = None
        self.summary = ""

    def _counts(self):
        return ((Tier.PLATINUM, self.stats.platinums), (Tier.GOLD, self.stats.by_tier[Tier.GOLD]),
                (Tier.SILVER, self.stats.by_tier[Tier.SILVER]), (Tier.BRONZE, self.stats.by_tier[Tier.BRONZE]))

    def counts_right(self) -> int:
        f = QFont()
        f.setPixelSize(14)
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(f)
        x = 96
        for _t, n in self._counts():
            x += 26 + fm.horizontalAdvance(str(n)) + 22
        return x

    def level_left(self) -> int:
        return max(self.width() - 260, self.counts_right() + 16)

    def paintEvent(self, _e) -> None:  # noqa: N802
        if self.stats is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        av = QRect(0, 8, 80, 80)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1b2f6e"))
        p.drawEllipse(av)
        if self.avatar is not None and not self.avatar.isNull():
            clip = QPainterPath()
            clip.addEllipse(av)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(av, self.avatar)
            p.restore()
        elif self.name:  # sem foto: a inicial do nome
            f0 = QFont()
            f0.setPixelSize(34)
            f0.setWeight(QFont.Bold)
            p.setFont(f0)
            p.setPen(QColor(238, 240, 246))
            p.drawText(av, Qt.AlignCenter, self.name[:1].upper())
        f = QFont()
        f.setPixelSize(22)
        f.setWeight(QFont.Bold)
        p.setFont(f)
        p.setPen(QColor(238, 240, 246))
        p.drawText(QRect(96, 8, 600, 30), Qt.AlignLeft | Qt.AlignVCenter, self.name)
        f.setPixelSize(14)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        x = 96
        for tier, n in self._counts():
            p.drawPixmap(QRect(x, 46, 22, 22), trophy_pixmap(tier, 44))
            p.drawText(QRect(x + 26, 46, 60, 22), Qt.AlignLeft | Qt.AlignVCenter, str(n))
            x += 26 + p.fontMetrics().horizontalAdvance(str(n)) + 22
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(MUTED)
        width = self.width() - 104  # below the level block: the whole row is free
        p.drawText(QRect(96, 74, width, 18), Qt.AlignLeft | Qt.AlignVCenter,
                   p.fontMetrics().elidedText(self.summary, Qt.ElideRight, width))
        f.setPixelSize(14)
        p.setFont(f)
        p.setPen(TEXT)
        lvl = strings.OV_LEVEL.format(level=self.stats.level)
        lx = self.level_left()
        lw = max(120, min(240, self.width() - lx - 8))
        p.drawText(QRect(lx, 12, lw, 24), Qt.AlignRight | Qt.AlignVCenter, lvl)
        track = QRect(lx, 44, lw, 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(62, 66, 74))
        p.drawRoundedRect(track, 3, 3)
        p.setBrush(QColor("#9fb4ff"))
        p.drawRoundedRect(QRect(track.left(), track.top(), int(track.width() * self.stats.level_progress), 6), 3, 3)
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 150))
        nxt = strings.OV_LEVEL_NEXT.format(pct=int(self.stats.level_progress * 100), next=self.stats.level + 1)
        p.drawText(QRect(lx, 56, lw, 20), Qt.AlignRight | Qt.AlignVCenter, nxt)
        p.end()


class _Card(QWidget):
    """A clickable card: one click (or Confirm) opens its game."""

    clicked = Signal(int)

    def __init__(self, view: "OverviewView") -> None:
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

    def texts(self) -> list[str]:
        """What the card says, in reading order."""
        raise NotImplementedError

    def height_for(self, width: int) -> int:
        raise NotImplementedError

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit(self.appid())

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
    def _text(p: QPainter, r: QRect, text: str, font: QFont, color: QColor, align=Qt.AlignLeft) -> None:
        p.setFont(font)
        p.setPen(color)
        p.drawText(r, align | Qt.AlignVCenter, QFontMetrics(font).elidedText(text, Qt.ElideRight, r.width()))

    @staticmethod
    def _bar(p: QPainter, r: QRect, fraction: float) -> None:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 34))
        p.drawRoundedRect(r, 3, 3)
        if fraction > 0:
            p.setBrush(ACCENT)
            p.drawRoundedRect(QRect(r.left(), r.top(), max(r.height(), int(r.width() * fraction)), r.height()), 3, 3)

    def _cover(self, p: QPainter, r: QRect, appid: int) -> None:
        path = QPainterPath()
        path.addRoundedRect(QRectF(r), 6, 6)
        pm = self._v.covers.get(appid, "cover")
        if pm is None or pm.isNull():
            p.fillPath(path, QColor(27, 47, 110))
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


class _ContinueCard(_Card):
    """The game played last, with the most common achievements still missing."""

    WIDE = 900
    ROW = 44

    def appid(self) -> int:
        return self.item.game.appid

    def _ach_texts(self, a: AchRow) -> tuple[str, str, str]:
        return (shown_name(a, set(), self._v.reveal_all), shown_description(a, set(), self._v.reveal_all),
                format_percent(a.percent) if a.percent is not None else "")

    def texts(self) -> list[str]:
        c: CurrentGame = self.item
        return [c.game.name, missing_text(c.game.total - c.game.unlocked), _count_text(c.game)] + [
            t for a in c.easiest for t in self._ach_texts(a)]

    def _list_height(self) -> int:
        return 26 + self.ROW * len(self.item.easiest) if self.item is not None else 0

    def height_for(self, width: int) -> int:
        return max(172, self._list_height() + 24) if width >= self.WIDE else 148 + self._list_height()

    def _draw(self, p: QPainter) -> None:
        c: CurrentGame = self.item
        g, w = c.game, self.width()
        wide = w >= self.WIDE
        ch = 148 if wide else 112
        cover = QRect(12, 12, int(ch / COVER_RATIO), ch)
        self._cover(p, cover, g.appid)
        x = cover.right() + 20
        info_w = (int(w * 0.56) if wide else w - 16) - x
        self._text(p, QRect(x, 14, info_w, 28), g.name, _font(20, QFont.Bold), TEXT)
        self._text(p, QRect(x, 48, info_w, 24), missing_text(g.total - g.unlocked), _font(16, QFont.DemiBold), ACCENT)
        self._bar(p, QRect(x, 82, info_w, 6), g.percent / 100)
        self._text(p, QRect(x, 94, info_w, 20), _count_text(g), _font(12), MUTED)
        lx, ly = (x + info_w + 28, 12) if wide else (16, ch + 24)
        lw = w - lx - 16
        if not c.easiest:
            return
        self._text(p, QRect(lx, ly, lw, 20), strings.OV_NEXT_UP, _font(12, QFont.DemiBold), MUTED)
        for i, a in enumerate(c.easiest):
            y = ly + 26 + i * self.ROW
            self._icon(p, QRect(lx, y + 2, 36, 36), a)
            name, desc, pct = self._ach_texts(a)
            tw = lw - 46 - 64
            self._text(p, QRect(lx + 46, y, tw, 20), name, _font(13, QFont.DemiBold), TEXT)
            self._text(p, QRect(lx + 46, y + 20, tw, 18), desc, _font(12), MUTED)
            if pct:
                self._text(p, QRect(lx + lw - 60, y, 60, 40), pct, _font(12), rarity_color(a.percent), Qt.AlignRight)


class _ReachCard(_Card):
    """A platinum within reach and why it is there."""

    MIN_W = 205

    def appid(self) -> int:
        return self.item.game.appid

    def texts(self) -> list[str]:
        r: PlatinumReach = self.item
        hardest = strings.OV_HARDEST.format(pct=format_percent(r.hardest)) if r.hardest is not None else ""
        return [r.game.name, missing_text(r.missing), _count_text(r.game), hardest, _played_text(r.game)]

    def height_for(self, width: int) -> int:
        return int((width - 16) * COVER_RATIO) + 116

    def _draw(self, p: QPainter) -> None:
        name, missing, count, hardest, played = self.texts()
        w = self.width() - 16
        cover = QRect(8, 8, w, int(w * COVER_RATIO))
        self._cover(p, cover, self.appid())
        y = cover.bottom() + 8
        self._text(p, QRect(10, y, w - 4, 20), name, _font(13, QFont.DemiBold), TEXT)
        self._text(p, QRect(10, y + 21, w - 4, 20), missing, _font(14, QFont.DemiBold), ACCENT)
        self._text(p, QRect(10, y + 21, w - 4, 20), count, _font(11), MUTED, Qt.AlignRight)
        self._bar(p, QRect(10, y + 46, w - 4, 5), self.item.game.percent / 100)
        self._text(p, QRect(10, y + 57, w - 4, 18), hardest, _font(12), MUTED)
        self._text(p, QRect(10, y + 75, w - 4, 18), played, _font(12), MUTED)


class _AchCard(_Card):
    """An unlocked achievement; `recent` cards say how long ago, the others how rare it is."""

    MIN_W = 290

    def __init__(self, view: "OverviewView", recent: bool) -> None:
        super().__init__(view)
        self._recent = recent

    def texts(self) -> list[str]:
        a: AchRow = self.item
        pct = format_percent(a.percent) if a.percent is not None else ""
        return [a.name, a.game, format_ago(a.unlocked_at or 0, time.time(), plain=True) if self._recent else pct]

    def height_for(self, _width: int) -> int:
        return 60

    def _draw(self, p: QPainter) -> None:
        a: AchRow = self.item
        name, game, side = self.texts()
        self._icon(p, QRect(8, 8, 44, 44), a)
        color = MUTED if self._recent or a.percent is None else rarity_color(a.percent)
        font = _font(12)
        sw = QFontMetrics(font).horizontalAdvance(side) + 4
        w = self.width() - 62 - 12
        self._text(p, QRect(62, 10, w, 20), name, _font(13, QFont.DemiBold), TEXT)
        self._text(p, QRect(62, 31, w - sw - 8, 18), game, font, MUTED)
        self._text(p, QRect(62 + w - sw, 31, sw, 18), side, font, color, Qt.AlignRight)


class _Section(QWidget):
    """Title, optional "See all" and a grid whose columns follow the width; hidden while empty."""

    def __init__(self, title: str, make, view: "OverviewView", key: str = "") -> None:
        super().__init__()
        self._make = make
        self._view = view
        self._cards: list[_Card] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QHBoxLayout()
        label = QLabel(f"<b>{title}</b>")
        label.setTextFormat(Qt.RichText)
        head.addWidget(label)
        head.addStretch(1)
        self.link = QLabel(f'<a href="{key}" style="{LINK}">{strings.OV_SEE_ALL} →</a>' if key else "")
        self.link.setTextFormat(Qt.RichText)
        self.link.linkActivated.connect(view.see_all.emit)
        head.addWidget(self.link)
        lay.addLayout(head)
        self._grid = QWidget()
        lay.addWidget(self._grid)
        self.hide()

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

    def cards(self) -> list[_Card]:
        return self._cards

    def columns(self) -> int:
        min_w = getattr(self._cards[0], "MIN_W", 0) if self._cards else 0
        if not min_w:
            return 1
        return next((n for n in (6, 3, 2) if (self.width() + GAP) // n - GAP >= min_w), 1)

    def rows(self) -> list[list[_Card]]:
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


class OverviewView(QWidget):
    see_all = Signal(str)
    open_game = Signal(int)

    def __init__(self, icons, covers, avatars=None) -> None:
        super().__init__()
        self.setObjectName("overview")
        self.setStyleSheet(STYLE + "QScrollArea, #ovbody { background: transparent; border: none; }" + SCROLLBAR_STYLE)
        self.icons = IconLoader(icons, 48)
        self.covers = IconLoader(CoverIcons(covers), 460)
        self.reveal_all = False
        self._avatars = IconLoader(avatars, 160) if avatars is not None else None
        self._avatar_url = ""
        self._header = _Header()
        self._header_text = ""
        self._selected: _Card | None = None
        body = QWidget()
        body.setObjectName("ovbody")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(24, 16, 24, 16)
        lay.setSpacing(18)
        lay.addWidget(self._header)
        self._sections: dict[str, _Section] = {
            "continue": _Section(strings.OV_CONTINUE, lambda: _ContinueCard(self), self),
            "reach": _Section(strings.OV_REACH, lambda: _ReachCard(self), self, "reach"),
            "recent": _Section(strings.OV_RECENT, lambda: _AchCard(self, True), self, "recent"),
            "rarest": _Section(strings.OV_RAREST, lambda: _AchCard(self, False), self, "rarest"),
        }
        for s in self._sections.values():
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
        self.icons.ready.connect(self._repaint_cards)
        self.covers.ready.connect(self._repaint_cards)
        if self._avatars is not None:
            self._avatars.ready.connect(self._refresh_avatar)
        self._clock = QTimer(self)  # keeps "5 min ago" true while the page stays open
        self._clock.setInterval(30_000)
        self._clock.timeout.connect(self._repaint_cards)
        self._clock.start()

    def _repaint_cards(self) -> None:
        for s in self._sections.values():
            for card in s.cards():
                card.update()

    def _refresh_avatar(self) -> None:
        pm = self._avatars.get(0, self._avatar_url) if self._avatars and self._avatar_url else None
        if pm is not None:
            self._header.avatar = pm
            self._header.update()

    def header_text(self) -> str:
        return self._header_text

    def section(self, key: str) -> _Section:
        return self._sections[key]

    # ---------- data ----------
    def set_data(self, profile: tuple[str, QPixmap | str | None], games, achs) -> None:
        """`profile` = (name, photo): the photo may be ready (QPixmap) or a URL to download."""
        name, avatar = profile
        stats = profile_stats(games)
        if isinstance(avatar, str):
            self._avatar_url, avatar = avatar, None
        self._header.name, self._header.stats = name, stats
        if avatar is not None or not self._avatar_url:
            self._header.avatar = avatar
        self._refresh_avatar()
        self._header.summary = strings.OV_SUMMARY.format(
            recent=unlocked_since(achs, time.time() - RECENT_DAYS * 86400),
            games=sum(0 < g.unlocked < g.total for g in games))
        self._header_text = f"{name} · {strings.OV_LEVEL.format(level=stats.level)} · {self._header.summary}"
        self._header.update()
        current = current_game(games, achs)
        self._sections["continue"].set_items([current] if current else [])
        self._sections["reach"].set_items(platinum_in_reach(games, achs, CARDS))
        self._sections["recent"].set_items(latest_unlocked(achs, CARDS))
        self._sections["rarest"].set_items(rarest_varied(achs, CARDS))
        if self._selected is not None and not any(self._selected in row for row in self._rows()):
            self._selected = None  # its card is gone

    def set_reveal_all(self, on: bool) -> None:
        self.reveal_all = bool(on)
        for card in self._sections["continue"].cards():
            card.set_item(card.item)

    # ---------- navigation ----------
    def _rows(self) -> list[list[_Card]]:
        return [row for s in self._sections.values() for row in s.rows()]

    def selected_card(self) -> _Card | None:
        return self._selected

    def _select(self, card: _Card) -> None:
        if self._selected is not None:
            self._selected.selected = False
            self._selected.update()
        self._selected = card
        card.selected = True
        card.update()
        self._scroll.ensureWidgetVisible(card, 0, 40)
        if card in self._rows()[0]:
            self._scroll.verticalScrollBar().setValue(0)  # the profile has no card: show it with the first row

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
                self.open_game.emit(self._selected.appid())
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
