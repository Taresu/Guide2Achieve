"""Wires detector events → remote data (in a thread) → notification queue."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Signal

from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.journey import Journey
from guide2achieve.core.presenter import build_platinum, build_trophy, demo_notification
from guide2achieve.core.tiers import Tier

log = logging.getLogger(__name__)


def _label(ev) -> str:
    name = ev.api_name if isinstance(ev, UnlockEvent) else "platinum"
    return f"app={ev.appid} {name}"


class Controller(QObject):
    _ready = Signal(object)
    _replay_ready = Signal(object)

    def __init__(self, queue, rarity, icons, lang: str, enabled: bool = True,
                 name_for: Callable[[int], str] = lambda appid: f"App {appid}",
                 journey_for: Callable[[int], tuple[str, Journey | None]] | None = None) -> None:
        super().__init__()
        self._queue = queue
        self._rarity = rarity
        self._icons = icons
        self._lang = lang
        self._name_for = name_for
        self._journey_for = journey_for
        self.enabled = enabled
        # a single worker: event order is preserved
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="g2a-fetch")
        self._ready.connect(self._queue.enqueue)
        self._replaying = False
        self._replay_ready.connect(self._on_replay)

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

    def _story(self, appid: int) -> tuple[str, Journey | None]:
        try:
            return self._journey_for(appid) if self._journey_for is not None else ("", None)
        except Exception:
            log.warning("no journey: app=%s", appid, exc_info=True)
            return "", None

    def demo_platinum(self, pick: Callable[[], int | None]) -> None:
        """A test Platinum with the story so far of a real game; the plain sample if there is none."""
        def build() -> None:
            n = demo_notification(Tier.PLATINUM)
            try:
                appid = pick()
                game, journey = self._story(appid) if appid is not None else ("", None)
                if journey is not None:
                    n = build_platinum(PlatinumEvent(0, journey.unlocked), game, self._percentages(appid), journey)
            except Exception:
                log.warning("no game for the test", exc_info=True)
            self._ready.emit(n)
        self._pool.submit(build)

    def replay(self, appid: int, source: Callable[[], tuple[str, Journey | None]], stay: float | None = None) -> None:
        """The Platinum of a game already finished; nothing if it isn't, or while another Platinum is shown."""
        if self._replaying or self._queue.has_platinum():
            return
        self._replaying = True

        def build() -> None:
            n = None
            try:
                game, journey = source()
                if journey is not None and journey.complete:
                    last = journey.last or journey.first
                    n = build_platinum(PlatinumEvent(appid, journey.total), game, self._percentages(appid), journey,
                                       last[1] if last else None, stay)
            except Exception:
                log.warning("no Platinum to replay: app=%s", appid, exc_info=True)
            self._replay_ready.emit(n)
        self._pool.submit(build)

    def _on_replay(self, n) -> None:
        self._replaying = False
        if n is not None:
            self._queue.enqueue(n)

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
                n = build_platinum(ev, self._name_for(ev.appid), pct, self._story(ev.appid)[1])
            else:
                return
        except Exception:
            log.exception("build failed: %s", _label(ev))
            return
        log.info("built: %s", _label(ev))
        self._ready.emit(n)  # delivered on the UI thread (queued connection)

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
