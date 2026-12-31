"""Wires detector events → remote data (in a thread) → notification queue."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Signal

from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.presenter import build_platinum, build_trophy

log = logging.getLogger(__name__)


def _label(ev) -> str:
    name = ev.api_name if isinstance(ev, UnlockEvent) else "platinum"
    return f"app={ev.appid} {name}"


class Controller(QObject):
    _ready = Signal(object)

    def __init__(self, queue, rarity, icons, lang: str, enabled: bool = True,
                 name_for: Callable[[int], str] = lambda appid: f"App {appid}") -> None:
        super().__init__()
        self._queue = queue
        self._rarity = rarity
        self._icons = icons
        self._lang = lang
        self._name_for = name_for
        self.enabled = enabled
        # a single worker: event order is preserved
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="g2a-fetch")
        self._ready.connect(self._queue.enqueue)

    def set_enabled(self, b: bool) -> None:
        self.enabled = bool(b)

    def handle(self, events: list) -> None:
        if not self.enabled:
            log.info("%d event(s) dropped: notifications are off", len(events))
            return
        for ev in events:
            log.info("detected: %s", _label(ev))
            self._pool.submit(self._build, ev)

    def _percentages(self, appid: int) -> dict[str, float]:
        try:
            return self._rarity.percentages(appid)
        except Exception:
            log.warning("no rarity: app=%s", appid, exc_info=True)
            return {}

    def _build(self, ev) -> None:
        try:
            pct = self._percentages(ev.appid)
            if isinstance(ev, UnlockEvent):
                icon = None
                if ev.achievement is not None:
                    try:
                        icon = self._icons.path_for(ev.appid, ev.achievement.icon)
                    except Exception:
                        log.warning("no icon: %s", _label(ev), exc_info=True)
                        icon = None
                n = build_trophy(ev, pct, self._lang, icon)
            elif isinstance(ev, PlatinumEvent):
                n = build_platinum(ev, self._name_for(ev.appid), pct)
            else:
                return
        except Exception:
            log.exception("build failed: %s", _label(ev))
            return
        log.info("built: %s", _label(ev))
        self._ready.emit(n)  # delivered on the UI thread (queued connection)

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
