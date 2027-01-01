"""The Platinum of a game finished before the app was there: shown once, a while after the game opens."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from guide2achieve.services.http import atomic_write

log = logging.getLogger(__name__)

FILE_NAME = "seen_platinums.json"
WAIT = 30.0     # seconds after the game opens: past the launcher and the first logos
STAY = 20.0     # seconds on screen: the story ends at half of it
EVERY_MS = 5000


class SeenPlatinums:
    """The games whose Platinum was already on screen, live or not."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path  # None = memory only
        try:
            raw = json.loads(path.read_text(encoding="utf-8")) if path is not None else []
        except (OSError, ValueError):
            raw = []
        self._games = {i for i in raw if type(i) is int} if isinstance(raw, list) else set()

    def has(self, appid: int) -> bool:
        return appid in self._games

    def mark(self, appid: int) -> None:
        if appid in self._games:
            return
        self._games.add(appid)
        if self._path is None:
            return
        try:
            atomic_write(self._path, json.dumps(sorted(self._games)).encode("utf-8"))
        except OSError:
            pass  # it may be shown once more on the next start


class OpenedGames:
    """Which games have been open long enough. One already open at the first look doesn't count."""

    def __init__(self, wait: float = WAIT) -> None:
        self._wait = wait
        self._since: dict[int, float] | None = None
        self._told: set[int] = set()

    def update(self, running: set[int], now: float) -> list[int]:
        if self._since is None:
            self._since, self._told = {}, set(running)
        self._told &= running
        self._since = {a: self._since.get(a, now) for a in running}
        due = [a for a in sorted(running - self._told) if now - self._since[a] >= self._wait]
        self._told.update(due)
        return due


class PlatinumSurprise(QObject):
    due = Signal(int)  # this game has been open for a while
    _looked = Signal(object)

    def __init__(self, running: Callable[[], list[tuple[int, int]]], wanted: Callable[[], bool] = lambda: True,
                 wait: float = WAIT, every_ms: int = EVERY_MS) -> None:
        super().__init__()
        self._running = running
        self._wanted = wanted
        self._games = OpenedGames(wait)
        self._looking = False
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="g2a-opened")  # the look takes some frames
        self._timer = QTimer(self)
        self._timer.setInterval(every_ms)
        self._timer.timeout.connect(self._ask)
        self._looked.connect(self._on_looked)

    def start(self) -> None:
        self._timer.start()
        self._ask()

    def stop(self) -> None:
        self._timer.stop()
        self._pool.shutdown(wait=True, cancel_futures=True)

    def _ask(self) -> None:
        if not self._looking and self._wanted():
            self._looking = True
            self._pool.submit(self._look)

    def _look(self) -> None:
        try:
            games = {appid for appid, _start in self._running()}
        except Exception:
            log.warning("running games unknown", exc_info=True)
            games = None
        self._looked.emit(games)

    def _on_looked(self, games: set[int] | None) -> None:
        self._looking = False
        if games is None:
            return
        for appid in self._games.update(games, time.monotonic()):
            self.due.emit(appid)
