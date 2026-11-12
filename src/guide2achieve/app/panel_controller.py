"""Abre/fecha o painel: carrega os dados numa thread e liga a navegação do controle."""

from __future__ import annotations

from collections.abc import Callable
import time
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, QTimer, Signal

from guide2achieve import strings


PAUSE_BUTTONS = {6, 7}  # Select/Back e Start: pausam a maioria dos jogos sozinhos


def combo_pauses_game(combo: list[int]) -> bool:
    """O combo do controle já aperta o botão de pausa do jogo? Então não mandamos Esc."""
    return bool(PAUSE_BUTTONS & set(combo))


class PanelController(QObject):
    _loaded = Signal(object)

    def __init__(self, panel, loader: Callable[[], object], watcher, pauser=None,
                 focus_delay_ms: int = 180, running: Callable[[], bool] | None = None,
                 blocked: Callable[[], bool] = lambda: False) -> None:
        super().__init__()
        self._blocked = blocked  # ex.: Sala de Troféus em foco — o atalho do painel não abre nada
        self._running = running
        self._paused_at = 0.0
        self._pauser = pauser
        self._paused_by_us = False
        self._skip_pause = False
        self._await_release = False
        self._close_on_release = False
        self._commit_on_show = False
        self._focus_delay_ms = focus_delay_ms
        self._panel = panel
        self._loader = loader
        self._watcher = watcher
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="g2a-panel")
        self._loading = False
        self._loaded.connect(self._show)
        panel.closed.connect(self._on_closed)
        watcher.nav.connect(self._on_nav)

    # ---- teclado: mostra no aperto, pausa e foca ao soltar (o Esc não vira Ctrl+Shift+Esc) ----
    def key_pressed(self) -> None:
        if self._blocked() and not self._panel.isVisible():
            self._await_release = False
            return
        if self._panel.isVisible() or self._loading:
            self._close_on_release = self._panel.isVisible()
            return
        self._close_on_release = False
        self._await_release = True
        self._loading = True
        self._skip_pause = False
        self._pool.submit(self._load)

    def key_released(self) -> None:
        if self._close_on_release:
            self._close_on_release = False
            self._panel.close_panel()
            return
        if not self._await_release:
            return
        self._await_release = False
        if self._panel.isVisible():
            self._commit_open()
        else:
            self._commit_on_show = True  # dados ainda carregando: finaliza ao mostrar

    def _commit_open(self) -> None:
        game_running = False
        if self._pauser is not None and self._running is not None:
            try:
                game_running = self._running()
            except Exception:
                game_running = False
        if game_running:
            self._pause_now()
            QTimer.singleShot(self._focus_delay(), self._activate)
        else:
            self._activate()

    def _focus_delay(self) -> int:
        getter = getattr(self._pauser, "focus_delay_ms", None)
        return getter() if callable(getter) else self._focus_delay_ms

    def toggle(self, skip_pause: bool = False) -> None:
        if self._panel.isVisible():
            self._panel.close_panel()
            return
        if self._loading:
            return
        self._loading = True
        self._skip_pause = skip_pause
        # pausa JÁ (em paralelo ao carregamento) se sabemos que há um jogo rodando
        if self._running is not None and self._pauser is not None and not skip_pause:
            try:
                game_running = self._running()
            except Exception:
                game_running = False
            if game_running:
                self._pause_now()
        self._pool.submit(self._load)

    def _load(self) -> None:
        try:
            data = self._loader()
        except Exception:
            data = None
        self._loaded.emit(data)

    def _show(self, data) -> None:
        if data is None:
            self._panel.show_message(strings.PANEL_NO_GAME)
        else:
            self._panel.show_data(data)
        if self._await_release or self._commit_on_show:  # fluxo do teclado
            self._panel.show_passive()
            self._watcher.nav_enabled = True
            if self._commit_on_show:
                self._commit_on_show = False
                self._commit_open()
            return
        if (self._running is None and data is not None and data.is_running
                and self._pauser is not None and not self._skip_pause):
            self._pause_now()
        if self._paused_by_us:
            # aparece JÁ, mas só pega o foco depois que o jogo recebeu a tecla de pausa inteira
            self._panel.show_passive()
            self._watcher.nav_enabled = True
            elapsed = (time.monotonic() - self._paused_at) * 1000
            QTimer.singleShot(max(0, int(self._focus_delay() - elapsed)), self._activate)
        else:
            self._open()

    def _activate(self) -> None:
        self._loading = False
        if self._panel.isVisible():
            self._panel.activate()

    def _pause_now(self) -> None:
        self._pauser.pause()  # o jogo ainda tem o foco: a tecla chega nele
        self._paused_by_us = True
        self._paused_at = time.monotonic()

    def _open(self) -> None:
        self._loading = False
        self._panel.open()
        self._watcher.nav_enabled = True

    def _on_nav(self, action) -> None:
        if self._panel.isVisible():
            self._panel.handle_nav(action)

    def _on_closed(self) -> None:
        self._watcher.nav_enabled = False
        if self._paused_by_us:
            self._paused_by_us = False
            # espera o foco voltar ao jogo antes de despausar
            QTimer.singleShot(self._focus_delay_ms, self._pauser.resume)

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
