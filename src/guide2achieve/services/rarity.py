"""Global percentage of each achievement, cached on disk."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

from guide2achieve.services.http import HttpGet, atomic_write, http_get

URL = "https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/?gameid={appid}"


class RarityCache:
    def __init__(self, cache_dir: Path, get: HttpGet = http_get,
                 now: Callable[[], float] = time.time, ttl: int = 86400) -> None:
        self._dir = cache_dir / "rarity"
        self._get = get
        self._now = now
        self._ttl = ttl

    def _read(self, appid: int) -> tuple[float, dict[str, float]] | None:
        try:
            raw = json.loads((self._dir / f"{appid}.json").read_text(encoding="utf-8"))
            return float(raw["fetched_at"]), {str(k): float(v) for k, v in raw["data"].items()}
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def percentages(self, appid: int) -> dict[str, float]:
        cached = self._read(appid)
        if cached and self._now() - cached[0] < self._ttl:
            return cached[1]
        try:
            body = json.loads(self._get(URL.format(appid=appid)))
            data = {str(a["name"]): float(a["percent"])
                    for a in body["achievementpercentages"]["achievements"]}
        except Exception:
            return cached[1] if cached else {}
        atomic_write(self._dir / f"{appid}.json",
                     json.dumps({"fetched_at": self._now(), "data": data}).encode())
        return data
