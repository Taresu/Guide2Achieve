"""Pauses the game when the panel opens by sending a key (default Esc ≈ Start in most PC games).\n\nThe key is sent via pynput (XTest on Linux, SendInput on Windows) BEFORE the panel takes focus and again AFTER focus\nreturns to the game. We can't "press Start" on the controller: a virtual controller needs\n/dev/uinput (root) on Linux and a driver (ViGEm) on Windows.\n"""

from __future__ import annotations

from collections.abc import Callable


HOLD_MS = 200  # games read the keyboard per frame: a 0 ms tap is lost; 200 ms covers low FPS


def tap_key(key: str, hold_ms: int = HOLD_MS, keyboard=None) -> None:
    """Aperta, segura `hold_ms` e solta a tecla (via XTest/pynput). Bloqueia por `hold_ms`."""
    import time

    from pynput.keyboard import Controller, Key

    k = getattr(Key, key, None) if len(key) > 1 else key
    if k is None:
        raise ValueError(f"tecla desconhecida: {key}")
    kb = keyboard or Controller()
    kb.press(k)
    try:
        time.sleep(hold_ms / 1000)
    finally:
        kb.release(k)


def _send_in_background(key: str, hold_ms: int = HOLD_MS) -> None:
    import threading

    threading.Thread(target=tap_key, args=(key, hold_ms), daemon=True, name="g2a-pause-key").start()


class GamePauser:
    def __init__(self, key: str = "esc", enabled: bool = True,
                 send: Callable[[str], None] | None = None, hold_ms: int = 200) -> None:
        self.key = key.strip().lower()
        self.enabled = enabled
        self.hold_ms = max(0, int(hold_ms))
        self._send = send or (lambda k: _send_in_background(k, self.hold_ms))
        self.paused = False

    def focus_delay_ms(self) -> int:
        """When the panel may take focus: after the key release plus a margin."""
        return self.hold_ms + 60

    def _tap(self) -> bool:
        try:
            self._send(self.key)
            return True
        except Exception:
            return False

    def pause(self) -> None:
        if self.enabled and self.key and not self.paused:
            self.paused = self._tap()

    def resume(self) -> None:
        if self.paused:
            self.paused = False
            self._tap()
