"""Global keyboard shortcut (pynput: X11 on Linux, a keyboard hook on Windows).

Does not block the key: the game also receives it.
"""

from __future__ import annotations

import os
import sys


def has_global_keyboard(platform: str = sys.platform) -> bool:
    """On Linux pynput needs an X server; on Windows the hook is always available."""
    return platform == "win32" or bool(os.environ.get("DISPLAY"))

from PySide6.QtCore import QObject, Signal


def is_valid_hotkey(spec: str) -> bool:
    if not spec:
        return False
    try:
        from pynput.keyboard import HotKey

        HotKey.parse(spec)
        return True
    except Exception:
        return False


class ReleaseHotKey:
    """Recognizes the shortcut and fires only when ALL keys are released.\n\n    That way the pause key sent afterwards does not reach the game together with Ctrl/Shift\n    (Ctrl+Shift+Esc pauses nothing).\n    """

    def __init__(self, spec: str) -> None:
        from pynput.keyboard import HotKey

        self._armed = False
        self._pressed: set = set()
        self._hk = HotKey(HotKey.parse(spec), self._arm)

    def _arm(self) -> None:
        self._armed = True

    def press(self, key) -> bool:
        self._pressed.add(key)
        self._hk.press(key)
        return False

    def pressed_now(self, key) -> bool:
        """Like press(), but tells whether THIS press completed the shortcut (to show the panel right away)."""
        was = self._armed
        self.press(key)
        return self._armed and not was

    def release(self, key) -> bool:
        self._pressed.discard(key)
        self._hk.release(key)
        if self._armed and not self._pressed:
            self._armed = False
            return True
        return False


class GlobalHotkey(QObject):
    pressed = Signal()    # shortcut complete (keys still held)
    activated = Signal()  # all keys released

    def __init__(self, spec: str) -> None:
        super().__init__()
        self._spec = spec
        self._listener = None

    def start(self) -> bool:
        if not has_global_keyboard() or not is_valid_hotkey(self._spec):
            return False
        try:
            from pynput.keyboard import Listener

            trigger = ReleaseHotKey(self._spec)
            holder: dict = {}

            def on_press(key):
                if trigger.pressed_now(holder["l"].canonical(key)):
                    self._fire_pressed()

            def on_release(key):
                if trigger.release(holder["l"].canonical(key)):
                    self._fire()

            listener = Listener(on_press=on_press, on_release=on_release)
            holder["l"] = listener
            listener.daemon = True
            listener.start()
            self._listener = listener
            return True
        except Exception:
            self._listener = None
            return False

    def stop(self) -> None:
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None

    def _fire_pressed(self) -> None:
        self.pressed.emit()

    def _fire(self) -> None:
        self.activated.emit()  # comes from the pynput thread → queued connection
