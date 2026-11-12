"""Observa appcache/stats e repassa os eventos do detector (spec §5.2)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

from guide2achieve.core.detector import StatsDiffer


class StatsWatcher(QObject):
    events = Signal(list)

    def __init__(self, differ: StatsDiffer, stats_dir: Path, poll_ms: int = 2000) -> None:
        super().__init__()
        self._differ = differ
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
