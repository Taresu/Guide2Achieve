"""Trophy Room — Friends: who is playing what, for how long, and their achievements in recent games."""

from __future__ import annotations

import time
from collections.abc import Callable

from PySide6.QtCore import QRect, QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from guide2achieve import strings
from guide2achieve.app.friends import Friend, FriendGame, FriendsData, FriendsFeed, FriendsWorker, PopularGame, popular_games
from guide2achieve.core.panel_model import format_ago
from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import GameRow
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.cards import ACCENT, COVER_RATIO, MUTED, TEXT, Card, CardPage, Section, font
from guide2achieve.ui.sala.hints import UP_DOWN, Hint, confirm
from guide2achieve.ui.trophies import trophy_pixmap

POPULAR = 6
GAMES_SHOWN = 3
GREEN = QColor("#a6e37a")
PROFILE_URL = "https://steamcommunity.com/profiles/{steamid}"
STORE_URL = "https://store.steampowered.com/app/{appid}"
_MESSAGES = {"friends_private": "FR_LIST_PRIVATE", "invalid_key": "FR_KEY_INVALID"}


def minutes_text(minutes: int) -> str:
    """`40 min`, `1 h 20 min`, `12 h`"""
    hours, rest = divmod(int(minutes), 60)
    if not hours:
        return f"{rest} min"
    return f"{hours} h {rest} min" if rest and hours < 10 else f"{hours} h"


def count_text(unlocked: int, total: int) -> str:
    return f"{unlocked}/{total} · {unlocked * 100 // total}%"


def session_text(f: Friend, now: float) -> str:
    minutes = int((now - f.since) // 60)
    if minutes < 1:
        return strings.FR_JUST_NOW
    return (strings.FR_FOR if f.exact else strings.FR_AT_LEAST).format(time=minutes_text(minutes))


class _FriendCard(Card):
    """Base of the cards about one friend: opens their Steam profile."""

    def key(self) -> str:
        return self.item.steamid

    def action(self) -> str:
        return strings.NAV_PROFILE

    def activate(self) -> None:
        self._v.open_url(PROFILE_URL.format(steamid=self.item.steamid))

    def _avatar(self, p: QPainter, r: QRect) -> None:
        f: Friend = self.item
        clip = QPainterPath()
        clip.addEllipse(QRectF(r))
        pm = self._v.avatar(f.avatar)
        if pm is not None and not pm.isNull():
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(r, pm)
            p.restore()
        else:
            p.fillPath(clip, QColor("#1b2f6e"))
            self._text(p, r, f.name[:1].upper(), font(18, QFont.Bold), TEXT, Qt.AlignHCenter)
        if f.online or f.playing is not None:
            p.setPen(Qt.NoPen)
            p.setBrush(GREEN if f.playing is not None else ACCENT)
            p.drawEllipse(QRect(r.right() - 10, r.bottom() - 10, 11, 11))

    def _game_icon(self, p: QPainter, r: QRect, g: FriendGame) -> None:
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(r), 4, 4)
        pm = self._v.icons.get(g.appid, g.icon)
        if pm is None or pm.isNull():
            p.fillPath(clip, QColor(255, 255, 255, 26))
            return
        p.save()
        p.setClipPath(clip)
        p.drawPixmap(r, pm)
        p.restore()


class _PlayingCard(_FriendCard):
    """A friend with a game open, next to the player's own progress in it."""

    MIN_W = 400

    def height_for(self, _width: int) -> int:
        return 142

    def texts(self) -> list[str]:
        f: Friend = self.item
        g = f.playing
        theirs = count_text(g.unlocked, g.total) if g.unlocked is not None else ""
        return [f.name, session_text(f, time.time()), g.name, theirs, self._v.mine_text(g.appid)]

    def _draw(self, p: QPainter) -> None:
        f: Friend = self.item
        g = f.playing
        name, session, game, theirs, mine = self.texts()
        w = self.width()
        self._avatar(p, QRect(12, 10, 36, 36))
        small = font(12)
        sw = min(QFontMetrics(small).horizontalAdvance(session) + 4, w // 2)
        self._text(p, QRect(58, 10, w - 58 - sw - 24, 36), name, font(14, QFont.DemiBold), TEXT)
        self._text(p, QRect(w - sw - 12, 10, sw, 36), session, small, GREEN, Qt.AlignRight)
        cover = QRect(12, 56, int(74 / COVER_RATIO), 74)
        self._cover(p, cover, g.appid)
        if self._v.covers.get(g.appid, "cover") is None:  # some games have no cover
            self._game_icon(p, QRect(cover.center().x() - 16, cover.center().y() - 16, 32, 32), g)
        x = cover.right() + 14
        cw = w - x - 14
        self._text(p, QRect(x, 54, cw, 20), game, font(13, QFont.DemiBold), TEXT)
        if theirs:
            self._bar(p, QRect(x, 80, cw, 5), g.unlocked / g.total)
            self._text(p, QRect(x, 90, cw, 18), theirs, small, TEXT)
        self._text(p, QRect(x, 110, cw, 18), mine, small, MUTED)


class _FriendGamesCard(_FriendCard):
    """A friend and what they played most in the last 2 weeks."""

    MIN_W = 330

    def height_for(self, _width: int) -> int:
        return 142

    def _status(self) -> str:
        f: Friend = self.item
        if f.online:
            return strings.FR_ONLINE
        if not f.last_seen:
            return strings.FR_LAST_SEEN_UNKNOWN
        when = format_ago(f.last_seen, time.time(), plain=True)
        return strings.FR_LAST_SEEN.format(when=when[:1].lower() + when[1:])

    def _note(self) -> str:
        """Why there are no games to list."""
        f: Friend = self.item
        if not f.loaded:
            return strings.FR_LOADING_GAMES
        if f.private:
            return strings.FR_PRIVATE
        return "" if f.games else strings.FR_NO_RECENT

    def _more(self) -> str:
        n = len(self.item.games) - GAMES_SHOWN
        return "" if n < 1 else strings.FR_ONE_MORE_GAME if n == 1 else strings.FR_MORE_GAMES.format(n=n)

    def _game_texts(self, g: FriendGame) -> tuple[str, str, str]:
        return g.name, minutes_text(g.minutes), f"{g.unlocked}/{g.total}" if g.unlocked is not None else ""

    def texts(self) -> list[str]:
        f: Friend = self.item
        return [f.name, self._status(), self._note(), self._more()] + [
            t for g in f.games[:GAMES_SHOWN] for t in self._game_texts(g)]

    def _draw(self, p: QPainter) -> None:
        f: Friend = self.item
        w = self.width()
        small = font(12)
        self._avatar(p, QRect(12, 10, 40, 40))
        self._text(p, QRect(62, 10, w - 74, 20), f.name, font(14, QFont.DemiBold), TEXT)
        more = self._more()
        mw = QFontMetrics(small).horizontalAdvance(more) + 4 if more else 0
        self._text(p, QRect(62, 31, w - 74 - mw, 18), self._status(), small, ACCENT if f.online else MUTED)
        self._text(p, QRect(w - 12 - mw, 31, mw, 18), more, small, MUTED, Qt.AlignRight)
        note = self._note()
        if note:
            self._text(p, QRect(12, 62, w - 24, 20), note, small, MUTED)
        for i, g in enumerate(f.games[:GAMES_SHOWN]):
            y = 60 + i * 25
            name, hours, count = self._game_texts(g)
            right = w - 12
            if g.complete:
                p.drawPixmap(QRect(right - 18, y + 1, 18, 18), trophy_pixmap(Tier.PLATINUM, 36))
            elif count:
                self._bar(p, QRect(right - 40, y + 8, 40, 5), g.unlocked / g.total)
            self._text(p, QRect(right - 112, y, 64, 20), count, small, TEXT, Qt.AlignRight)
            self._text(p, QRect(right - 182, y, 66, 20), hours, small, MUTED, Qt.AlignRight)
            self._game_icon(p, QRect(12, y, 20, 20), g)
            self._text(p, QRect(40, y, right - 182 - 44, 20), name, small, TEXT)


class _PopularCard(Card):
    """A game several friends are playing; opens it in the library, or in the store."""

    MIN_W = 205

    def key(self) -> str:
        return f"app {self.item.appid}"

    def _owned(self) -> bool:
        return self._v.mine(self.item.appid) is not None

    def action(self) -> str:
        return strings.NAV_OPEN if self._owned() else strings.NAV_STORE

    def activate(self) -> None:
        if self._owned():
            self.clicked.emit(self.item.appid)
        else:
            self._v.open_url(STORE_URL.format(appid=self.item.appid))

    def height_for(self, width: int) -> int:
        return int((width - 16) * COVER_RATIO) + 78

    def texts(self) -> list[str]:
        g: PopularGame = self.item
        hours = minutes_text(g.minutes)
        who = strings.FR_ONE_FRIEND.format(hours=hours) if g.friends == 1 else \
            strings.FR_N_FRIENDS.format(n=g.friends, hours=hours)
        return [g.name, who, self._v.mine_text(g.appid)]

    def _draw(self, p: QPainter) -> None:
        name, who, mine = self.texts()
        w = self.width() - 16
        cover = QRect(8, 8, w, int(w * COVER_RATIO))
        self._cover(p, cover, self.item.appid)
        y = cover.bottom() + 6
        self._text(p, QRect(10, y, w - 4, 20), name, font(13, QFont.DemiBold), TEXT)
        self._text(p, QRect(10, y + 21, w - 4, 18), who, font(12), ACCENT)
        self._text(p, QRect(10, y + 40, w - 4, 18), mine, font(12), MUTED)


class FriendsView(CardPage):
    def __init__(self, icons, covers, avatars, feed: Callable[[], FriendsFeed | None],
                 open_url: Callable[[str], None] | None = None) -> None:
        super().__init__(icons, covers)
        self._feed = feed
        self.open_url = open_url or (lambda url: QDesktopServices.openUrl(QUrl(url)))
        self._library: dict[int, GameRow] = {}
        self._data: FriendsData | None = None
        self._avatars = IconLoader(avatars.temporary(), 96) if avatars is not None else None
        top = QWidget()
        lay = QVBoxLayout(top)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self._message = QLabel()
        self._message.setWordWrap(True)
        self._message.setStyleSheet("font-size: 15px; font-weight: 600;")
        note = QLabel(strings.FR_NOTE)
        note.setWordWrap(True)
        note.setStyleSheet("color: #9aa4b8; font-size: 12px;")
        lay.addWidget(self._message)
        lay.addWidget(note)
        self._build(top, {
            "playing": Section(strings.FR_PLAYING, lambda: _PlayingCard(self), self),
            "online": Section(strings.FR_ONLINE, lambda: _FriendGamesCard(self), self),
            "popular": Section(strings.FR_POPULAR, lambda: _PopularCard(self), self),
            "offline": Section(strings.FR_OFFLINE, lambda: _FriendGamesCard(self), self),
        })
        if self._avatars is not None:
            self._avatars.ready.connect(self._repaint_cards)
        self._worker = FriendsWorker()
        self._worker.updated.connect(self.set_data)
        self._worker.failed.connect(self._on_failed)

    # ---------- reading only while visible ----------
    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self.start()

    def hideEvent(self, e) -> None:  # noqa: N802
        super().hideEvent(e)  # another page, minimized or closed
        self.stop()

    def start(self) -> None:
        feed = self._feed()
        if feed is None:
            self.set_data(FriendsData((), False))
            self._message.setText(strings.FR_NO_KEY)
            return
        if self._data is None or not self._data.friends:
            self._message.setText(strings.FR_LOADING)
        self._worker.start(feed)

    def stop(self) -> None:
        self._worker.stop()

    def is_reading(self) -> bool:
        return self._worker.is_running()

    # ---------- data ----------
    def set_library(self, games: list[GameRow]) -> None:
        self._library = {g.appid: g for g in games}
        self._repaint_cards()

    def mine(self, appid: int) -> GameRow | None:
        return self._library.get(appid)

    def mine_text(self, appid: int) -> str:
        g = self.mine(appid)
        if g is None:
            return strings.FR_NOT_IN_LIBRARY if appid else ""
        return strings.FR_YOU.format(count=count_text(g.unlocked, g.total)) if g.total else ""

    def avatar(self, url: str):
        return self._avatars.get(0, url) if self._avatars is not None else None

    def message(self) -> str:
        return self._message.text()

    def _on_failed(self, kind: str) -> None:
        self._message.setText(getattr(strings, _MESSAGES.get(kind, "FR_NETWORK")))

    def set_data(self, data: FriendsData) -> None:
        self._data = data
        selected = self._selected.key() if self._selected is not None else None
        playing, online = data.playing(), data.online()
        if data.friends:
            text = strings.FR_SUMMARY.format(total=len(data.friends), online=len(playing) + len(online),
                                             playing=len(playing))
            self._message.setText(f"{text} · {strings.FR_LOADING_DETAILS}" if data.loading else text)
        else:
            self._message.setText(strings.FR_NONE)
        self._sections["playing"].set_items(playing)
        self._sections["online"].set_items(online)
        self._sections["popular"].set_items(popular_games(data.friends, POPULAR))
        self._sections["offline"].set_items(data.offline())
        if selected is not None:  # the highlight stays on the same friend or game, not on the same place
            self._keep_selection(selected)

    def _keep_selection(self, key: str) -> None:
        self.nav_leave()
        card = next((c for row in self._rows() for c in row if c.key() == key), None)
        if card is not None:
            self._selected = card
            card.selected = True
            card.update()

    def nav_hints(self) -> list[Hint]:
        return [(UP_DOWN, strings.NAV_MOVE), confirm(self._selected.action() if self._selected else strings.NAV_PROFILE)]
