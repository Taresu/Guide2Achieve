"""Observa appcache/stats e repassa os eventos do detector (spec §5.2)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

from guide2achieve.core.detector import StatsDiffer
from guide2achieve.steam.userstats import parse_userstats_name


class StatsWatcher(QObject):
    events = Signal(list)
    stats_changed = Signal(int)  # appid whose stats file Steam rewrote (any stat, not only unlocks)

    def __init__(self, differ: StatsDiffer, stats_dir: Path, poll_ms: int = 2000) -> None:
        super().__init__()
        self._differ = differ
        self._dir = stats_dir
        self._mtimes: dict[Path, int] | None = None
        self._fs = QFileSystemWatcher([str(stats_dir)], self)
        self._fs.directoryChanged.connect(self._scan)
        self._timer = QTimer(self)
        self._timer.setInterval(poll_ms)
        self._timer.timeout.connect(self._scan)

    def start(self) -> None:
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _scan(self, *_args) -> None:
        events = self._differ.scan()
        if events:
            self.events.emit(events)
        self._check_mtimes()

    def _check_mtimes(self) -> None:
        current: dict[Path, int] = {}
        for path in self._dir.glob("UserGameStats_*.bin"):
            try:
                current[path] = path.stat().st_mtime_ns
            except OSError:
                continue
        previous, self._mtimes = self._mtimes, current
        if previous is None:  # first scan only records
            return
        for path, mtime in current.items():
            parsed = parse_userstats_name(path.name)
            if parsed is not None and previous.get(path) != mtime:
                self.stats_changed.emit(parsed[1])
