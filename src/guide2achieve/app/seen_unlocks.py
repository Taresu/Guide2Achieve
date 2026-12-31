"""Remembers, per game, the newest unlock the player has already seen in a panel."""

from __future__ import annotations

import json
from pathlib import Path

from guide2achieve.services.http import atomic_write

FILE_NAME = "seen_unlocks.json"


class SeenUnlocks:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path  # None = memory only
        self._data: dict[str, int] = {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8")) if path is not None else {}
        except (OSError, ValueError):
            raw = {}
        if isinstance(raw, dict):
            self._data = {str(k): v for k, v in raw.items() if isinstance(v, int) and not isinstance(v, bool)}

    def last(self, appid: int) -> int | None:
        """Time of the newest unlock already seen; None if this game was never shown."""
        return self._data.get(str(appid))

    def mark(self, appid: int, newest: int) -> None:
        if newest <= self._data.get(str(appid), -1):
            return
        self._data[str(appid)] = newest
        if self._path is None:
            return
        try:
            atomic_write(self._path, json.dumps(self._data, sort_keys=True).encode("utf-8"))
        except OSError:
            pass  # only the "New" mark is lost on the next start
