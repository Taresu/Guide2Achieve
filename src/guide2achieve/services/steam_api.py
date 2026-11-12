"""Cliente da Steam Web API (com a chave do próprio usuário). A chave nunca aparece em erros."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlencode

from guide2achieve.services.http import HttpError, http_get

BASE = "https://api.steampowered.com"
Kind = Literal["invalid_key", "profile_private", "no_stats", "rate_limited", "server", "network"]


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
                # 403 {"game":{}}: beta/playtest/fora da loja — jogo sem conquistas disponíveis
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
            raise SteamApiError("server", None, "resposta inválida") from None

    def owned_games(self) -> list[OwnedGame]:
        resp = self._call("IPlayerService/GetOwnedGames/v1/", steamid=self.steamid,
                          include_appinfo=1, include_played_free_games=1).get("response", {})
        if "games" not in resp:
            raise SteamApiError("profile_private", None, "lista de jogos indisponível")
        return [OwnedGame(int(g["appid"]), str(g.get("name", "")), int(g.get("playtime_forever", 0)),
                          int(g.get("rtime_last_played", 0))) for g in resp["games"]]

    def profile(self) -> Profile:
        players = self._call("ISteamUser/GetPlayerSummaries/v2/", steamids=self.steamid) \
            .get("response", {}).get("players", [])
        if not players:
            raise SteamApiError("profile_private", None, "perfil não encontrado")
        p = players[0]
        return Profile(int(p.get("steamid", self.steamid)), str(p.get("personaname", "")), str(p.get("avatarfull", "")))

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

    def player_achievements(self, appid: int) -> dict[str, int | None]:
        stats = self._call("ISteamUserStats/GetPlayerAchievements/v1/", steamid=self.steamid,
                           appid=appid, l=self.lang).get("playerstats", {})
        if stats.get("success") is False:
            err = str(stats.get("error", ""))
            if "not public" in err:
                raise SteamApiError("profile_private", None, err)
            raise SteamApiError("no_stats", None, err)
        return {str(a["apiname"]): (int(a.get("unlocktime", 0)) if a.get("achieved") else None)
                for a in stats.get("achievements", []) or []}
