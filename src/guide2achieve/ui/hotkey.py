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


class ReleaseHotKey:
    """Reconhece o atalho e só dispara quando TODAS as teclas forem soltas.

    Assim a tecla de pausa enviada depois não chega ao jogo junto com Ctrl/Shift
    (Ctrl+Shift+Esc não pausa nada).
    """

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
        """Como press(), mas diz se ESTE aperto completou o atalho (para mostrar o painel já)."""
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
    pressed = Signal()    # atalho completo (teclas ainda seguras)
    activated = Signal()  # todas as teclas soltas

    def __init__(self, spec: str) -> None:
        super().__init__()
        self._spec = spec
        self._listener = None

    def start(self) -> bool:
        if not os.environ.get("DISPLAY") or not is_valid_hotkey(self._spec):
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
        self.activated.emit()  # vem da thread do pynput → conexão enfileirada
