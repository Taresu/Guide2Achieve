"""Pausa o jogo ao abrir o painel enviando uma tecla (padrão Esc ≈ Start na maioria dos jogos de PC).

A tecla é enviada via XTest (pynput) ANTES de o painel pegar o foco e de novo DEPOIS que o
foco volta ao jogo. Não dá para "apertar Start" no controle: criar um controle virtual exige
/dev/uinput (root).
"""

from __future__ import annotations

from collections.abc import Callable


def _pynput_send(key: str) -> None:
    from pynput.keyboard import Controller, Key

    k = getattr(Key, key, None) if len(key) > 1 else key
    if k is None:
        raise ValueError(f"tecla desconhecida: {key}")
    kb = Controller()
    kb.press(k)
    kb.release(k)


class GamePauser:
    def __init__(self, key: str = "esc", enabled: bool = True,
                 send: Callable[[str], None] | None = None) -> None:
        self.key = key.strip().lower()
        self.enabled = enabled
        self._send = send or _pynput_send
        self.paused = False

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
