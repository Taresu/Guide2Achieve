"""Achievement icons, downloaded once from the Steam CDN."""

from __future__ import annotations

import re
from collections.abc import Callable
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

    def downloaded(self, wanted: Callable[[int], bool] = lambda appid: True) -> list[Path]:
        """Pictures on disk, of the games `wanted` accepts."""
        folders = [d for d in sorted(self._dir.glob("*")) if d.name.isdecimal() and wanted(int(d.name))]
        return [p for d in folders for p in sorted(d.glob("*.*"))]


COVER_URL = "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg"


class CoverCache:
    """Cover (460×215 header) of each game, downloaded once."""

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


AVATAR_HOSTS = frozenset({"avatars.steamstatic.com", "avatars.akamai.steamstatic.com",
                          "avatars.cloudflare.steamstatic.com", "steamcdn-a.akamaihd.net"})


class AvatarCache:
    """Foto de perfil (avatarfull), baixada uma vez. Só aceita URLs https dos hosts de avatar da Steam."""

    def __init__(self, cache_dir: Path, get: HttpGet = http_get) -> None:
        self._dir = cache_dir / "avatars"
        self._get = get
        self._temp = None

    def temporary(self) -> "AvatarCache":
        """Other people's photos: same source, in a folder deleted when the returned cache goes away."""
        import tempfile

        temp = tempfile.TemporaryDirectory(prefix="guide2achieve-")
        cache = AvatarCache(Path(temp.name), self._get)
        cache._temp = temp
        return cache

    def path_for(self, _appid: int, url: str) -> Path | None:
        import hashlib
        from urllib.parse import urlparse

        try:
            parsed = urlparse(url)
        except ValueError:
            return None
        if parsed.scheme != "https" or parsed.hostname not in AVATAR_HOSTS:
            return None
        path = self._dir / f"{hashlib.sha1(url.encode()).hexdigest()}.jpg"
        if path.is_file():
            return path
        try:
            atomic_write(path, self._get(url))
        except Exception:
            return None
        return path
