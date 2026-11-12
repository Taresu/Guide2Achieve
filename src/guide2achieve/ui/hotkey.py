"""Atalho de teclado global (X11, via pynput). Não bloqueia a tecla: o jogo também a recebe."""

from __future__ import annotations

import os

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


class GlobalHotkey(QObject):
    activated = Signal()

    def __init__(self, spec: str) -> None:
        super().__init__()
        self._spec = spec
        self._listener = None

    def start(self) -> bool:
        if not os.environ.get("DISPLAY") or not is_valid_hotkey(self._spec):
            return False
        try:
            from pynput.keyboard import GlobalHotKeys

            self._listener = GlobalHotKeys({self._spec: self._fire})
            self._listener.daemon = True
            self._listener.start()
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

    def _fire(self) -> None:
        self.activated.emit()  # vem da thread do pynput → conexão enfileirada
