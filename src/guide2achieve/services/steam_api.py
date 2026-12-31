"""Steam Web API client (with the user's own key). The key never appears in errors."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlencode

from guide2achieve.services.http import HttpError, http_get

BASE = "https://api.steampowered.com"
Kind = Literal["invalid_key", "profile_private", "no_stats", "rate_limited", "server", "network", "friends_private",
               "not_found", "self"]


@dataclass(frozen=True)
class OwnedGame:
    appid: int
    name: str
    playtime_min: int
    last_played: int


@dataclass(frozen=True)
class Profile:
    steamid: int
    persona: str
    avatar_url: str


@dataclass(frozen=True)
class Player:
    """Another Steam user. The API also returns real names and places: they are never read."""

    steamid: str
    name: str
    avatar_url: str
    online: bool
    last_seen: int
    appid: int = 0  # 0 with a `game`: something that isn't a Steam app
    game: str = ""


@dataclass(frozen=True)
class RecentGame:
    appid: int
    name: str
    minutes: int  # in the last 2 weeks
    icon: str = ""  # file name of the small square game icon


@dataclass(frozen=True)
class SchemaAchievement:
    api_name: str
    name: str
    description: str
    hidden: bool
    icon: str
    icon_gray: str


class SteamApiError(Exception):
    def __init__(self, kind: Kind, status: int | None = None, detail: str = "") -> None:
        super().__init__(f"{kind} ({status})" if status else kind)
        self.kind = kind
        self.status = status
        self.detail = detail  # trecho do corpo da resposta, nunca a URL

    def __repr__(self) -> str:
        return f"SteamApiError(kind={self.kind!r}, status={self.status!r})"


def _file(url: str) -> str:
    return url.rsplit("/", 1)[-1] if url else ""


class SteamApi:
    def __init__(self, key: str, steamid: int, lang: str = "english",
                 get: Callable[[str], bytes] = http_get) -> None:
        self._key = key
        self.steamid = steamid
        self.lang = lang
        self._get = get

    def __repr__(self) -> str:
        return f"SteamApi(steamid={self.steamid})"

    def _call(self, path: str, **params) -> dict:
        url = f"{BASE}/{path}?{urlencode({'key': self._key, 'format': 'json', **params})}"
        try:
            raw = self._get(url)
        except HttpError as e:
            body = e.body.decode("utf-8", "replace")[:300]
            if "Profile is not public" in body:
                raise SteamApiError("profile_private", e.status, body) from None
            if "no stats" in body.lower() or body.strip().replace(" ", "") == '{"game":{}}':
                # 403 {"game":{}}: beta/playtest/delisted — game with no available achievements
                raise SteamApiError("no_stats", e.status, body) from None
            if e.status in (401, 403):
                raise SteamApiError("invalid_key", e.status, body) from None
            if e.status == 429:
                raise SteamApiError("rate_limited", e.status) from None
            if e.status >= 500:
                raise SteamApiError("server", e.status) from None
            raise SteamApiError("server", e.status, body) from None
        except OSError as e:
            raise SteamApiError("network", None, type(e).__name__) from None
        try:
            return json.loads(raw)
        except ValueError:
            raise SteamApiError("server", None, "invalid response") from None

    def owned_games(self, steamid: str | None = None) -> list[OwnedGame]:
        """Of the account, or of another user."""
        resp = self._call("IPlayerService/GetOwnedGames/v1/", steamid=steamid or self.steamid,
                          include_appinfo=1, include_played_free_games=1).get("response", {})
        if "games" not in resp:
            raise SteamApiError("profile_private", None, "game list unavailable")
        return [OwnedGame(int(g["appid"]), str(g.get("name", "")), int(g.get("playtime_forever", 0)),
                          int(g.get("rtime_last_played", 0))) for g in resp["games"]]

    def profile(self) -> Profile:
        players = self._call("ISteamUser/GetPlayerSummaries/v2/", steamids=self.steamid) \
            .get("response", {}).get("players", [])
        if not players:
            raise SteamApiError("profile_private", None, "profile not found")
        p = players[0]
        return Profile(int(p.get("steamid", self.steamid)), str(p.get("personaname", "")), str(p.get("avatarfull", "")))

    def friend_ids(self) -> list[str]:
        try:
            found = self._call("ISteamUser/GetFriendList/v1/", steamid=self.steamid, relationship="friend")
        except SteamApiError as e:
            if e.status == 401:  # documented answer for a private friends list
                raise SteamApiError("friends_private", e.status) from None
            raise
        return [str(f["steamid"]) for f in found.get("friendslist", {}).get("friends", [])]

    def players(self, steamids: list[str]) -> list[Player]:
        """Status of up to 100 users."""
        found = self._call("ISteamUser/GetPlayerSummaries/v2/", steamids=",".join(steamids))
        out = []
        for p in found.get("response", {}).get("players", []):
            gameid = int(p.get("gameid", 0) or 0)
            out.append(Player(str(p["steamid"]), str(p.get("personaname", "")), str(p.get("avatarfull", "")),
                              int(p.get("personastate", 0)) > 0, int(p.get("lastlogoff", 0)),
                              gameid if gameid < 2 ** 31 else 0, str(p.get("gameextrainfo", ""))))
        return out

    def resolve_vanity(self, name: str) -> str:
        """SteamID of a custom profile address (steamcommunity.com/id/<name>)."""
        found = self._call("ISteamUser/ResolveVanityURL/v1/", vanityurl=name).get("response", {})
        if found.get("success") != 1:
            raise SteamApiError("not_found", None, "no such profile")
        return str(found["steamid"])

    def recently_played(self, steamid: str) -> list[RecentGame] | None:
        """Games of the last 2 weeks; None when that user's game details are not visible."""
        resp = self._call("IPlayerService/GetRecentlyPlayedGames/v1/", steamid=steamid, count=0).get("response", {})
        if "total_count" not in resp:
            return None
        return [RecentGame(int(g["appid"]), str(g.get("name", "")), int(g.get("playtime_2weeks", 0)),
                           f"{g['img_icon_url']}.jpg" if g.get("img_icon_url") else "")
                for g in resp.get("games", [])]

    def schema(self, appid: int) -> list[SchemaAchievement]:
        try:
            game = self._call("ISteamUserStats/GetSchemaForGame/v2/", appid=appid, l=self.lang).get("game", {})
        except SteamApiError as e:
            if e.kind == "no_stats":
                return []
            raise
        achs = game.get("availableGameStats", {}).get("achievements", []) or []
        return [SchemaAchievement(str(a["name"]), str(a.get("displayName", a["name"])), str(a.get("description", "")),
                                  bool(a.get("hidden", 0)), _file(a.get("icon", "")), _file(a.get("icongray", "")))
                for a in achs]

    def player_achievements(self, appid: int, steamid: str | None = None) -> dict[str, int | None]:
        """Of the account, or of another user."""
        stats = self._call("ISteamUserStats/GetPlayerAchievements/v1/", steamid=steamid or self.steamid,
                           appid=appid, l=self.lang).get("playerstats", {})
        if stats.get("success") is False:
            err = str(stats.get("error", ""))
            if "not public" in err:
                raise SteamApiError("profile_private", None, err)
            raise SteamApiError("no_stats", None, err)
        return {str(a["apiname"]): (int(a.get("unlocktime", 0)) if a.get("achieved") else None)
                for a in stats.get("achievements", []) or []}
