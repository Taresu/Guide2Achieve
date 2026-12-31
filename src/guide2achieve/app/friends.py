"""What the player's Steam friends are playing. Kept in memory only, and read only while the Friends page is open."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

from guide2achieve.services.ratelimit import RateLimiter, call_with_retry
from guide2achieve.services.steam_api import Player, RecentGame, SteamApiError

POLL_S = 60          # who is online and playing
LIST_S = 30 * 60     # the friends list and each friend's recent games
PROGRESS_S = 10 * 60  # achievements in the game being played
GAMES_PER_FRIEND = 3
EMIT_S = 0.7
_HIDDEN_KINDS = ("profile_private", "invalid_key", "no_stats")  # per friend: a 401/403 is that friend's privacy


@dataclass(frozen=True)
class FriendGame:
    appid: int
    name: str
    minutes: int = 0  # in the last 2 weeks
    unlocked: int | None = None  # None = not known (still loading, private or no achievements)
    total: int = 0
    icon: str = ""

    @property
    def complete(self) -> bool:
        return self.total > 0 and self.unlocked == self.total


@dataclass(frozen=True)
class Friend:
    steamid: str
    name: str
    avatar: str
    online: bool
    last_seen: int
    playing: FriendGame | None = None
    since: float = 0.0   # when this app first saw the current game open
    exact: bool = False  # True: the app saw the game being opened; False: it was already open
    games: tuple[FriendGame, ...] = ()
    loaded: bool = False   # recent games already read
    private: bool = False  # game details not visible to the player


@dataclass(frozen=True)
class PopularGame:
    appid: int
    name: str
    friends: int
    minutes: int


@dataclass(frozen=True)
class FriendsData:
    friends: tuple[Friend, ...]
    loading: bool

    def playing(self) -> list[Friend]:
        return [f for f in self.friends if f.playing is not None]

    def online(self) -> list[Friend]:
        return [f for f in self.friends if f.online and f.playing is None]

    def offline(self) -> list[Friend]:
        return [f for f in self.friends if not f.online and f.playing is None]


def popular_games(friends: tuple[Friend, ...], limit: int) -> list[PopularGame]:
    """Games most friends played in the last 2 weeks; ties by hours."""
    found: dict[int, list] = {}
    for f in friends:
        for g in f.games:
            entry = found.setdefault(g.appid, [g.name, 0, 0])
            entry[1] += 1
            entry[2] += g.minutes
    games = [PopularGame(appid, *v) for appid, v in found.items()]
    return sorted(games, key=lambda g: (-g.friends, -g.minutes, g.name.lower()))[:limit]


class FriendsFeed:
    def __init__(self, api, limiter: RateLimiter | None = None, clock: Callable[[], float] = time.time,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self._api = api
        self._limiter = limiter
        self._clock = clock
        self._sleep = sleep
        self._ids: list[str] = []
        self._ids_at = 0.0
        self._players: list[Player] = []
        self._polled_at = 0.0
        self._sessions: dict[str, tuple[int | str, float, bool]] = {}  # steamid -> (game, since, exact)
        self._recent: dict[str, tuple[float, list[RecentGame] | None]] = {}
        self._progress: dict[tuple[str, int], tuple[float, tuple[int, int] | None]] = {}

    def _call(self, fn):
        if self._limiter is not None:
            self._limiter.wait()
        return call_with_retry(fn, sleep=self._sleep)

    def poll_due(self) -> bool:
        return self._clock() - self._polled_at >= POLL_S

    def poll(self) -> None:
        """Friends list (when old) and everyone's status."""
        now = self._clock()
        if not self._ids_at or now - self._ids_at > LIST_S:
            self._ids = self._call(self._api.friend_ids)
            self._ids_at = now
        players: list[Player] = []
        for i in range(0, len(self._ids), 100):
            chunk = self._ids[i:i + 100]
            players += self._call(lambda c=chunk: self._api.players(c))
        now = self._clock()
        watched = self._polled_at and now - self._polled_at < 3 * POLL_S  # else the game may have been reopened unseen
        before = {p.steamid: p for p in self._players} if watched else {}
        sessions = {}
        for p in players:
            game = p.appid or p.game
            if not game:
                continue
            old = self._sessions.get(p.steamid) if watched else None
            sessions[p.steamid] = old if old and old[0] == game else (game, now, p.steamid in before)
        self._players, self._sessions, self._polled_at = players, sessions, now

    def _order(self) -> list[Player]:
        return sorted(self._players, key=lambda p: (not p.game, not p.online, -p.last_seen, p.name.lower()))

    def _wanted(self, p: Player) -> list[tuple[int, float]]:
        """(appid, how long its progress stays valid)"""
        recent = [g.appid for g in (self._recent.get(p.steamid, (0, None))[1] or [])[:GAMES_PER_FRIEND]]
        playing = [(p.appid, PROGRESS_S)] if p.appid else []
        return playing + [(a, LIST_S) for a in recent if a != p.appid]

    def _load_progress(self, p: Player, appid: int) -> None:
        try:
            unlocks = self._call(lambda: self._api.player_achievements(appid, p.steamid))
            value = (sum(t is not None for t in unlocks.values()), len(unlocks)) if unlocks else None
        except SteamApiError as e:
            if e.kind not in _HIDDEN_KINDS:
                raise
            value = None
        self._progress[(p.steamid, appid)] = (self._clock(), value)

    def _progress_due(self, p: Player, appid: int, ttl: float) -> bool:
        found = self._progress.get((p.steamid, appid))
        return found is None or self._clock() - found[0] > ttl

    def details(self) -> Iterator[None]:
        """Reads what is missing or old, one request per step: games being played first, then everyone's games."""
        order = self._order()
        for p in order:
            if p.appid and self._progress_due(p, p.appid, PROGRESS_S):
                self._load_progress(p, p.appid)
                yield
        for p in order:
            if p.steamid in self._recent and self._clock() - self._recent[p.steamid][0] <= LIST_S:
                continue
            try:
                games = self._call(lambda s=p.steamid: self._api.recently_played(s))
            except SteamApiError as e:
                if e.kind not in _HIDDEN_KINDS:
                    raise
                games = None
            if games is not None:
                games = sorted(games, key=lambda g: -g.minutes)
            self._recent[p.steamid] = (self._clock(), games)
            yield
        for p in order:
            for appid, ttl in self._wanted(p):
                if self._progress_due(p, appid, ttl):
                    self._load_progress(p, appid)
                    yield

    def _game(self, p: Player, appid: int, name: str, minutes: int, icon: str = "") -> FriendGame:
        value = self._progress.get((p.steamid, appid), (0, None))[1]
        return FriendGame(appid, name, minutes, *(value or (None, 0)), icon)

    def snapshot(self, loading: bool = False) -> FriendsData:
        out = []
        for p in self._order():
            recent = self._recent.get(p.steamid)
            games = recent[1] if recent and recent[1] else []
            playing = None
            if p.game:
                minutes, icon = next(((g.minutes, g.icon) for g in games if g.appid == p.appid), (0, ""))
                playing = self._game(p, p.appid, p.game, minutes, icon)
            _g, since, exact = self._sessions.get(p.steamid, (0, 0.0, False))
            out.append(Friend(p.steamid, p.name, p.avatar_url, p.online, p.last_seen, playing, since, exact,
                              tuple(self._game(p, g.appid, g.name, g.minutes, g.icon) for g in games),
                              recent is not None, recent is not None and recent[1] is None))
        return FriendsData(tuple(out), loading)


class FriendsWorker(QObject):
    """Runs a feed in the background between start() and stop()."""

    updated = Signal(object)  # FriendsData
    failed = Signal(str)      # SteamApiError kind

    def __init__(self) -> None:
        super().__init__()
        self._stop: threading.Event | None = None
        self._busy = threading.Lock()  # a stopped run may still be waiting for Steam: the next one waits for it

    def is_running(self) -> bool:
        return self._stop is not None

    def start(self, feed: FriendsFeed) -> None:
        self.stop()
        self._stop = threading.Event()
        threading.Thread(target=self._run, args=(feed, self._stop), daemon=True, name="g2a-friends").start()

    def stop(self) -> None:
        if self._stop is not None:
            self._stop.set()
            self._stop = None

    def _emit(self, stop: threading.Event, signal, value) -> None:
        if stop.is_set():
            return
        try:
            signal.emit(value)
        except RuntimeError:  # the page was destroyed meanwhile
            stop.set()

    def _run(self, feed: FriendsFeed, stop: threading.Event) -> None:
        with self._busy:
            while not stop.is_set():
                try:
                    if feed.poll_due():
                        feed.poll()
                    self._emit(stop, self.updated, feed.snapshot(loading=True))
                    self._details(feed, stop)
                    self._emit(stop, self.updated, feed.snapshot())
                except SteamApiError as e:
                    self._emit(stop, self.failed, e.kind)
                except Exception:  # never takes the app down
                    self._emit(stop, self.failed, "server")
                stop.wait(POLL_S)

    def _details(self, feed: FriendsFeed, stop: threading.Event) -> None:
        shown = time.monotonic()
        for _ in feed.details():
            if stop.is_set():
                return
            if feed.poll_due():  # a long first load does not freeze who is online
                feed.poll()
            if time.monotonic() - shown >= EMIT_S:
                shown = time.monotonic()
                self._emit(stop, self.updated, feed.snapshot(loading=True))
