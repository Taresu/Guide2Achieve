"""Abre/fecha o painel: carrega os dados numa thread e liga a navegação do controle."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Signal

from guide2achieve import strings


class PanelController(QObject):
    _loaded = Signal(object)

    def __init__(self, panel, loader: Callable[[], object], watcher) -> None:
        super().__init__()
        self._panel = panel
        self._loader = loader
        self._watcher = watcher
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="g2a-panel")
        self._loading = False
        self._loaded.connect(self._show)
        panel.closed.connect(self._on_closed)
        watcher.nav.connect(self._on_nav)

    def toggle(self) -> None:
        if self._panel.isVisible():
            self._panel.close_panel()
            return
        if self._loading:
            return
        self._loading = True
        self._pool.submit(self._load)

    def _load(self) -> None:
        try:
            data = self._loader()
        except Exception:
            data = None
        self._loaded.emit(data)

    def _show(self, data) -> None:
        self._loading = False
        if data is None:
            self._panel.show_message(strings.PANEL_NO_GAME)
        else:
            self._panel.show_data(data)
        self._panel.open()
        self._watcher.nav_enabled = True

    def _on_nav(self, action) -> None:
        if self._panel.isVisible():
            self._panel.handle_nav(action)

    def _on_closed(self) -> None:
        self._watcher.nav_enabled = False

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
