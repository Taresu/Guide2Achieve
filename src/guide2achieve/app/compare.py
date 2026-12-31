"""Another player's achievements next to the player's own. Kept in memory only, read only while the page is open."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from guide2achieve.core.collection import rarest_varied
from guide2achieve.core.tiers import Tier, tier_for
from guide2achieve.services.library_db import AchRow, GameRow
from guide2achieve.services.ratelimit import RateLimiter, call_with_retry
from guide2achieve.services.steam_api import OwnedGame, Player, SteamApiError

RAREST = 6
_HIDDEN_KINDS = ("profile_private", "invalid_key", "no_stats")
_STEAMID = re.compile(r"7656119\d{10}")
_LINK = re.compile(r"(?:https?://)?(?:www\.)?steamcommunity\.com/(profiles|id)/([^/?#\s]+)", re.IGNORECASE)
_NAME = re.compile(r"[A-Za-z0-9_-]{2,64}")

Target = tuple[str, str]  # ("id", steamid) or ("vanity", custom name)


def parse_profile(text: str) -> Target | None:
    """A profile link, a SteamID64 or a custom name, as typed by the player."""
    text = text.strip()
    link = _LINK.match(text)
    if link:
        kind, value = link.group(1).lower(), link.group(2)
        if kind == "profiles":
            return ("id", value) if _STEAMID.fullmatch(value) else None
        return ("vanity", value) if _NAME.fullmatch(value) else None
    if _STEAMID.fullmatch(text):
        return "id", text
    return ("vanity", text) if _NAME.fullmatch(text) else None


@dataclass(frozen=True)
class Comparison:
    player: Player
    games: tuple[GameRow, ...]       # theirs, already read
    unlocked: tuple[AchRow, ...]     # theirs, in the games already read
    owned: frozenset[int]
    unlocks: dict[int, dict[str, int | None] | None]  # appid -> api name -> when; None = not visible
    named: frozenset[int]            # games whose achievement names are known
    done: int
    total: int
    loading: bool


class CompareFeed:
    live = False  # read once

    def __init__(self, api, target: Target, me: str, library: list[AchRow], rarity,
                 limiter: RateLimiter | None = None, sleep: Callable[[float], None] = time.sleep) -> None:
        self._api = api
        self._target = target
        self._me = me
        self._rarity = rarity
        self._limiter = limiter
        self._sleep = sleep
        self._mine: dict[int, dict[str, AchRow]] = {}
        for a in library:
            self._mine.setdefault(a.appid, {})[a.api_name] = a
        self._player: Player | None = None
        self._owned: list[OwnedGame] = []
        self._jobs: list[OwnedGame] = []
        self._unlocks: dict[int, dict[str, int | None] | None] = {}
        self._games: dict[int, GameRow] = {}
        self._achs: dict[int, list[AchRow]] = {}
        self._named: set[int] = set(self._mine)

    def _call(self, fn):
        if self._limiter is not None:
            self._limiter.wait()
        return call_with_retry(fn, sleep=self._sleep)

    def poll_due(self) -> bool:
        return self._player is None

    def poll(self) -> None:
        """Who it is and which games they have."""
        kind, value = self._target
        if kind == "vanity":
            value = self._call(lambda: self._api.resolve_vanity(value))
            self._target = ("id", value)
        if value == self._me:
            raise SteamApiError("self")
        found = self._call(lambda: self._api.players([value]))
        if not found:
            raise SteamApiError("not_found")
        self._owned = self._call(lambda: self._api.owned_games(value))
        self._jobs = sorted((g for g in self._owned if g.playtime_min > 0),
                            key=lambda g: (g.appid not in self._mine, -g.playtime_min))
        self._player = found[0]

    def details(self) -> Iterator[None]:
        """Games in common first, then the others, then the names of the rarest ones from other games."""
        for g in self._jobs:
            if g.appid not in self._unlocks:
                self._read(g)
                yield
        for a in rarest_varied(self._all(), RAREST):
            if a.appid not in self._named:
                self._name(a.appid)
                yield

    def _read(self, g: OwnedGame) -> None:
        try:
            unlocks = self._call(lambda: self._api.player_achievements(g.appid, self._player.steamid))
        except SteamApiError as e:
            if e.kind not in _HIDDEN_KINDS:
                raise
            unlocks = {} if e.kind == "no_stats" else None
        if unlocks:
            pct = self._rarity.percentages(g.appid) if any(t is not None for t in unlocks.values()) else {}
            tiers = {t: [0, 0] for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)}
            rows = []
            for api, when in unlocks.items():
                percent = pct.get(api)
                count = tiers[tier_for(percent)]
                count[1] += 1
                if when is None:
                    continue
                count[0] += 1
                own = self._mine.get(g.appid, {}).get(api)
                rows.append(AchRow(g.appid, g.name, api, own.name if own else api, own.description if own else "",
                                   own.hidden if own else False, own.icon if own else "", own.icon_gray if own else "",
                                   percent, when))
            self._achs[g.appid] = rows
            self._games[g.appid] = GameRow(g.appid, g.name, g.playtime_min, g.last_played, True, len(unlocks), len(rows),
                                           {t: (n, total) for t, (n, total) in tiers.items()})
        self._unlocks[g.appid] = unlocks

    def _name(self, appid: int) -> None:
        try:
            info = {s.api_name: s for s in self._call(lambda: self._api.schema(appid))}
        except SteamApiError as e:
            if e.kind not in _HIDDEN_KINDS:
                raise
            info = {}
        self._achs[appid] = [
            AchRow(a.appid, a.game, a.api_name, s.name, s.description, s.hidden, s.icon, s.icon_gray, a.percent, a.unlocked_at)
            if (s := info.get(a.api_name)) else a for a in self._achs[appid]]
        self._named.add(appid)

    def _all(self) -> list[AchRow]:
        return [a for rows in list(self._achs.values()) for a in rows]

    def snapshot(self, loading: bool = False) -> Comparison:
        return Comparison(self._player, tuple(self._games.values()), tuple(self._all()),
                          frozenset(g.appid for g in self._owned), dict(self._unlocks), frozenset(self._named),
                          sum(g.appid in self._unlocks for g in self._jobs), len(self._jobs), loading)
