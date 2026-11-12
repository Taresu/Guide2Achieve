"""Ícones das conquistas, baixados uma vez da CDN da Steam."""

from __future__ import annotations

import re
from pathlib import Path

from guide2achieve.services.http import HttpGet, atomic_write, http_get

URL = "https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/{appid}/{icon}"
_SAFE = re.compile(r"^[A-Za-z0-9._-]+$")


class IconCache:
    def __init__(self, cache_dir: Path, get: HttpGet = http_get) -> None:
        self._dir = cache_dir / "icons"
        self._get = get

    def path_for(self, appid: int, icon: str) -> Path | None:
        if not icon or not _SAFE.match(icon) or icon.startswith("."):
            return None
        path = self._dir / str(appid) / icon
        if path.is_file():
            return path
        try:
            atomic_write(path, self._get(URL.format(appid=appid, icon=icon)))
        except Exception:
            return None
        return path


COVER_URL = "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg"


class CoverCache:
    """Capa (header 460×215) de cada jogo, baixada uma vez."""

    def __init__(self, cache_dir: Path, get: HttpGet = http_get) -> None:
        self._dir = cache_dir / "covers"
        self._get = get

    def path_for(self, appid: int, _icon: str = "") -> Path | None:
        path = self._dir / f"{int(appid)}.jpg"
        if path.is_file():
            return path
        try:
            atomic_write(path, self._get(COVER_URL.format(appid=int(appid))))
        except Exception:
            return None
        return path
