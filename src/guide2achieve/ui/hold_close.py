"""Holding B / ○ or Esc closes a notification that waits for the player. Nothing is captured: the game hears them too."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import QElapsedTimer, QObject, QTimer, Signal

from guide2achieve.ui.gamepad import JsEvent
from guide2achieve.ui.hotkey import has_global_keyboard

CLOSE_BUTTON = 1  # the right one: B / ○
REPEAT_GAP_MS = 60  # X11 repeats a held key as release + press


class HoldToClose(QObject):
    progress = Signal(float)
    completed = Signal()
    _key = Signal(bool)  # from the keyboard's thread

    def __init__(self, hold_s: float = 1.0, keyboard: bool = True) -> None:
        super().__init__()
        self.keyboard_ok = False
        self._ms = hold_s * 1000
        self._keyboard = keyboard
        self._raw = None
        self._listener = None
        self._held: set[str] = set()
        self._leaving: dict[str, QTimer] = {}
        self._clock = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._key.connect(lambda down: self.press("esc") if down else self.release("esc"))

    def start(self, raw=None) -> None:
        self._raw = raw
        if raw is not None:
            raw.connect(self._on_raw)
        if self._keyboard and has_global_keyboard():
            self._listen()

    def stop(self) -> None:
        if self._raw is not None:
            try:
                self._raw.disconnect(self._on_raw)
            except RuntimeError:  # the watcher is already gone: the app is closing
                pass
            self._raw = None
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
        for timer in self._leaving.values():
            timer.stop()
        self._held.clear()
        self._timer.stop()

    def _listen(self) -> None:
        try:
            from pynput.keyboard import Key, Listener

            self._listener = Listener(on_press=lambda k: self._key.emit(True) if k == Key.esc else None,
                                      on_release=lambda k: self._key.emit(False) if k == Key.esc else None)
            self._listener.daemon = True
            self._listener.start()
        except Exception:  # no keyboard to listen to: the controller and the mouse remain
            self._listener = None
            return
        # on Wayland the keys of native windows never arrive
        self.keyboard_ok = not (sys.platform.startswith("linux") and os.environ.get("XDG_SESSION_TYPE") == "wayland")

    def _on_raw(self, ev: JsEvent) -> None:
        if ev.kind == "button" and ev.number == CLOSE_BUTTON:
            (self.press if ev.value else self.release)("pad")

    def press(self, source: str) -> None:
        if source in self._leaving:
            self._leaving[source].stop()
        if not self._held:
            self._clock.start()
            self._timer.start()
        self._held.add(source)

    def release(self, source: str) -> None:
        timer = self._leaving.get(source)
        if timer is None:
            timer = self._leaving[source] = QTimer(self)
            timer.setSingleShot(True)
            timer.setInterval(REPEAT_GAP_MS)
            timer.timeout.connect(lambda: self._released(source))
        timer.start()

    def _released(self, source: str) -> None:
        self._held.discard(source)
        if not self._held and self._timer.isActive():
            self._timer.stop()
            self.progress.emit(0.0)

    def _tick(self) -> None:
        k = min(1.0, self._clock.elapsed() / self._ms)
        self.progress.emit(k)
        if k >= 1:
            self._timer.stop()
            self.completed.emit()
