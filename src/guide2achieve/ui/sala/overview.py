"""Trophy Room — Overview: profile, the game to continue, platinums within reach, recent and rare unlocks."""

from __future__ import annotations

import time
from datetime import datetime

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget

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
from guide2achieve.ui.sala.cards import ACCENT, COVER_RATIO, MUTED, TEXT, Card, CardPage, Section, font
from guide2achieve.ui.sala.common import shown_description, shown_name
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.trophies import trophy_pixmap

CARDS = 6  # per section: fills whole rows with 1, 2, 3 or 6 columns
RECENT_DAYS = 30
CHIP_PAD = 8


def missing_text(n: int) -> str:
    return strings.OV_MISSING_ONE if n == 1 else strings.OV_MISSING.format(n=n)


def _count_text(g: GameRow) -> str:
    return f"{g.unlocked}/{g.total} · {int(g.percent)}%"


def _played_text(g: GameRow) -> str:
    if not g.last_played:
        return ""
    return strings.OV_PLAYED.format(date=datetime.fromtimestamp(g.last_played).strftime(strings.DATE_FORMAT))


class _CountChip(Card):
    """How many trophies of a tier there are; opens them."""

    def __init__(self, view: "OverviewView", tier: Tier) -> None:
        super().__init__(view)
        self.tier = tier
        self.setToolTip(strings.OV_TIER_TIP.format(tier=tier.label))

    def appid(self) -> int:
        return 0

    def key(self) -> str:
        return self.tier.value

    def texts(self) -> list[str]:
        return [self.tier.label, str(self.item)]

    def activate(self) -> None:
        if self.item:
            self._v.see_tier.emit(self.tier)

    def _draw(self, p: QPainter) -> None:
        p.drawPixmap(QRect(CHIP_PAD, 4, 22, 22), trophy_pixmap(self.tier, 44))
        self._text(p, QRect(CHIP_PAD + 26, 4, self.width() - CHIP_PAD - 26, 22), str(self.item), font(14), TEXT)


class _Header(QWidget):
    def __init__(self, view: "OverviewView | None" = None) -> None:
        super().__init__()
        self.chips: list[_CountChip] = []
        for tier in (Tier.PLATINUM, Tier.GOLD, Tier.SILVER, Tier.BRONZE) if view is not None else ():
            chip = _CountChip(view, tier)
            chip.setParent(self)
            self.chips.append(chip)
        self.setFixedHeight(96)
        self.name = ""
        self.avatar: QPixmap | None = None
        self.stats = None
        self.summary = ""

    def _counts(self):
        return ((Tier.PLATINUM, self.stats.platinums), (Tier.GOLD, self.stats.by_tier[Tier.GOLD]),
                (Tier.SILVER, self.stats.by_tier[Tier.SILVER]), (Tier.BRONZE, self.stats.by_tier[Tier.BRONZE]))

    def place_chips(self) -> None:
        x = 96
        for chip, (_tier, n) in zip(self.chips, self._counts()):
            chip.set_item(n)
            w = 26 + QFontMetrics(font(14)).horizontalAdvance(str(n))
            chip.setGeometry(x - CHIP_PAD, 42, w + 2 * CHIP_PAD + 2, 30)
            chip.show()
            x += w + 22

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


class _ContinueCard(Card):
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
        self._text(p, QRect(x, 14, info_w, 28), g.name, font(20, QFont.Bold), TEXT)
        self._text(p, QRect(x, 48, info_w, 24), missing_text(g.total - g.unlocked), font(16, QFont.DemiBold), ACCENT)
        self._bar(p, QRect(x, 82, info_w, 6), g.percent / 100)
        self._text(p, QRect(x, 94, info_w, 20), _count_text(g), font(12), MUTED)
        lx, ly = (x + info_w + 28, 12) if wide else (16, ch + 24)
        lw = w - lx - 16
        if not c.easiest:
            return
        self._text(p, QRect(lx, ly, lw, 20), strings.OV_NEXT_UP, font(12, QFont.DemiBold), MUTED)
        for i, a in enumerate(c.easiest):
            y = ly + 26 + i * self.ROW
            self._icon(p, QRect(lx, y + 2, 36, 36), a)
            name, desc, pct = self._ach_texts(a)
            tw = lw - 46 - 64
            self._text(p, QRect(lx + 46, y, tw, 20), name, font(13, QFont.DemiBold), TEXT)
            self._text(p, QRect(lx + 46, y + 20, tw, 18), desc, font(12), MUTED)
            if pct:
                self._text(p, QRect(lx + lw - 60, y, 60, 40), pct, font(12), rarity_color(a.percent), Qt.AlignRight)


class _ReachCard(Card):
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
        self._text(p, QRect(10, y, w - 4, 20), name, font(13, QFont.DemiBold), TEXT)
        self._text(p, QRect(10, y + 21, w - 4, 20), missing, font(14, QFont.DemiBold), ACCENT)
        self._text(p, QRect(10, y + 21, w - 4, 20), count, font(11), MUTED, Qt.AlignRight)
        self._bar(p, QRect(10, y + 46, w - 4, 5), self.item.game.percent / 100)
        self._text(p, QRect(10, y + 57, w - 4, 18), hardest, font(12), MUTED)
        self._text(p, QRect(10, y + 75, w - 4, 18), played, font(12), MUTED)


class _AchCard(Card):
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
        small = font(12)
        sw = QFontMetrics(small).horizontalAdvance(side) + 4
        w = self.width() - 62 - 12
        self._text(p, QRect(62, 10, w, 20), name, font(13, QFont.DemiBold), TEXT)
        self._text(p, QRect(62, 31, w - sw - 8, 18), game, small, MUTED)
        self._text(p, QRect(62 + w - sw, 31, sw, 18), side, small, color, Qt.AlignRight)


class OverviewView(CardPage):
    see_tier = Signal(object)  # Tier

    def __init__(self, icons, covers, avatars=None) -> None:
        super().__init__(icons, covers)
        self.reveal_all = False
        self._avatars = IconLoader(avatars, 160) if avatars is not None else None
        self._avatar_url = ""
        self._header = _Header(self)
        self._header_text = ""
        self._build(self._header, {
            "continue": Section(strings.OV_CONTINUE, lambda: _ContinueCard(self), self),
            "reach": Section(strings.OV_REACH, lambda: _ReachCard(self), self, "reach"),
            "recent": Section(strings.OV_RECENT, lambda: _AchCard(self, True), self, "recent"),
            "rarest": Section(strings.OV_RAREST, lambda: _AchCard(self, False), self, "rarest"),
        })
        if self._avatars is not None:
            self._avatars.ready.connect(self._refresh_avatar)

    def _refresh_avatar(self) -> None:
        pm = self._avatars.get(0, self._avatar_url) if self._avatars and self._avatar_url else None
        if pm is not None:
            self._header.avatar = pm
            self._header.update()

    def header_text(self) -> str:
        return self._header_text

    def section(self, key: str) -> _Section:
        return self._sections[key]

    # ---------- navigation ----------
    def count_chips(self) -> list[_CountChip]:
        return self._header.chips

    def _first(self) -> Card | None:
        """Where the arrows start: the game to continue, not the counts above it."""
        return next((row[0] for row in super()._rows()), None)

    def _rows(self) -> list[list[Card]]:
        rows = super()._rows()
        return [list(self._header.chips), *rows] if rows else []

    def _select(self, card: Card) -> None:
        super()._select(card)
        if card is self._first():
            self._scroll.verticalScrollBar().setValue(0)

    def nav_enter(self) -> None:
        if self._selected is None and self._first() is not None:
            self._select(self._first())

    def handle_nav(self, action: NavAction) -> bool:
        if (self._selected is None and self._first() is not None
                and action in (NavAction.LEFT, NavAction.RIGHT, NavAction.UP, NavAction.DOWN)):
            self._select(self._first())
            return True
        return super().handle_nav(action)

    # ---------- data ----------
    def set_data(self, profile: tuple[str, QPixmap | str | None], games, achs) -> None:
        """`profile` = (name, photo): the photo may be ready (QPixmap) or a URL to download."""
        name, avatar = profile
        stats = profile_stats(games)
        if isinstance(avatar, str):
            self._avatar_url, avatar = avatar, None
        self._header.name, self._header.stats = name, stats
        self._header.place_chips()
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
