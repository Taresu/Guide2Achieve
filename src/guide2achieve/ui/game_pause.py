"""Pausa o jogo ao abrir o painel enviando uma tecla (padrão Esc ≈ Start na maioria dos jogos de PC).

A tecla é enviada via XTest (pynput) ANTES de o painel pegar o foco e de novo DEPOIS que o
foco volta ao jogo. Não dá para "apertar Start" no controle: criar um controle virtual exige
/dev/uinput (root).
"""

from __future__ import annotations

from collections.abc import Callable


HOLD_MS = 200  # jogos leem o teclado por quadro: um toque de 0 ms é perdido; 200 ms cobre FPS baixo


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
        """Quando o painel pode pegar o foco: depois do soltar da tecla + folga."""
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
