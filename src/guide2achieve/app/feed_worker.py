"""Reads Steam in the background for a page, only while that page is open."""

from __future__ import annotations

import threading
import time

from PySide6.QtCore import QObject, Signal

from guide2achieve.services.steam_api import SteamApiError

POLL_S = 60  # between readings of a live feed, and before trying again after a failure
EMIT_S = 0.7
_TEMPORARY = ("rate_limited", "server", "network")


class FeedWorker(QObject):
    """Reads a feed in the background between start() and stop().

    A feed has poll_due(), poll(), details() (one request per step), snapshot(loading) and `live`:
    False ends the reading once everything is loaded.
    """

    updated = Signal(object)  # the feed's snapshot
    failed = Signal(str)      # SteamApiError kind

    def __init__(self) -> None:
        super().__init__()
        self._stop: threading.Event | None = None
        self._busy = threading.Lock()  # a stopped run may still be waiting for Steam: the next one waits for it

    def is_running(self) -> bool:
        return self._stop is not None

    def start(self, feed) -> None:
        self.stop()
        self._stop = threading.Event()
        threading.Thread(target=self._run, args=(feed, self._stop), daemon=True, name="g2a-feed").start()

    def stop(self) -> None:
        if self._stop is not None:
            self._stop.set()
            self._stop = None

    def _emit(self, stop: threading.Event, signal, value) -> None:
        if stop.is_set():
            return
        try:
            signal.emit(value)
        except RuntimeError:  # the page was destroyed meanwhile
            stop.set()

    def _run(self, feed, stop: threading.Event) -> None:
        with self._busy:
            while not stop.is_set():
                try:
                    if feed.poll_due():
                        feed.poll()
                    self._emit(stop, self.updated, feed.snapshot(loading=True))
                    self._details(feed, stop)
                    self._emit(stop, self.updated, feed.snapshot())
                    if not feed.live:
                        return
                except SteamApiError as e:
                    self._emit(stop, self.failed, e.kind)
                    if not feed.live and e.kind not in _TEMPORARY:
                        return
                except Exception:  # never takes the app down
                    self._emit(stop, self.failed, "server")
                stop.wait(POLL_S)

    def _details(self, feed, stop: threading.Event) -> None:
        shown = time.monotonic()
        for _ in feed.details():
            if stop.is_set():
                return
            if feed.poll_due():  # a long first load does not freeze who is online
                feed.poll()
            if time.monotonic() - shown >= EMIT_S:
                shown = time.monotonic()
                self._emit(stop, self.updated, feed.snapshot(loading=True))
