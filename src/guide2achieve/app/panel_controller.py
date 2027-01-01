"""Opens/closes the panel: loads data in a thread and enables controller navigation."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, QTimer, Signal

from guide2achieve import strings

log = logging.getLogger(__name__)

PAUSE_BUTTONS = {6, 7}  # Select/Back and Start: pause most games on their own


def combo_pauses_game(combo: list[int]) -> bool:
    """Does the controller combo already press the game's pause button? Then we don't send Esc."""
    return bool(PAUSE_BUTTONS & set(combo))


class PanelController(QObject):
    _loaded = Signal(object, object)  # the data, and the achievement to open
    _reloaded = Signal(object)

    def __init__(self, panel, loader: Callable[[], object], watcher, pauser=None,
                 focus_delay_ms: int = 180, running: Callable[[], bool] | None = None,
                 blocked: Callable[[], bool] = lambda: False,
                 load_app: Callable[[int], object] | None = None,
                 recent: Callable[[], tuple[int, str] | None] = lambda: None) -> None:
        super().__init__()
        self._blocked = blocked  # e.g. Trophy Room focused — the panel shortcut does nothing
        self._load_app = load_app
        self._recent = recent  # the trophy just shown: the shortcuts open its details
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
        self._reloaded.connect(panel.update_data)
        panel.closed.connect(self._on_closed)
        watcher.nav.connect(self._on_nav)

    # ---- keyboard: show on press, pause and focus on release (Esc doesn't become Ctrl+Shift+Esc) ----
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
        self._pool.submit(self._load, self._recent())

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
            self._commit_on_show = True  # data still loading: finish when shown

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

    def open_achievement(self, appid: int, key: str) -> None:
        """Opens the panel on an achievement, or moves the open panel to it."""
        if self._panel.isVisible() and not self._loading:
            self._loading = True
            self._pool.submit(self._load, (appid, key))
        elif not self._panel.isVisible():
            self.toggle(target=(appid, key))

    def toggle(self, skip_pause: bool = False, recent: bool = False, target: tuple[int, str] | None = None) -> None:
        if self._panel.isVisible():
            self._panel.close_panel()
            return
        if self._loading:
            return
        self._loading = True
        self._skip_pause = skip_pause
        # pause NOW (in parallel with loading) if we know a game is running
        if self._running is not None and self._pauser is not None and not skip_pause:
            try:
                game_running = self._running()
            except Exception:
                game_running = False
            if game_running:
                self._pause_now()
        self._pool.submit(self._load, self._recent() if recent else target)

    def stats_changed(self, appid: int) -> None:
        """Steam rewrote a game's stats: refresh the open panel if it shows that game."""
        if self._panel.isVisible() and self._panel.data_appid() == appid:
            self._pool.submit(self._reload)

    def _reload(self) -> None:
        try:
            data = self._loader()
        except Exception:
            data = None
        self._reloaded.emit(data)

    def _load(self, target: tuple[int, str] | None = None) -> None:
        data = None
        if target is not None and self._load_app is not None:
            try:
                data = self._load_app(target[0])
            except Exception:
                log.warning("game not loaded: app=%s", target[0], exc_info=True)
        if data is None:
            try:
                data = self._loader()
            except Exception:
                data = None
        self._loaded.emit(data, target)

    def _show(self, data, target: tuple[int, str] | None = None) -> None:
        self._present(data)
        if target is not None and data is not None and data.appid == target[0]:
            self._panel.show_achievement(target[1])

    def _present(self, data) -> None:
        if data is None:
            self._panel.show_message(strings.PANEL_NO_GAME)
        else:
            self._panel.show_data(data)
        if self._await_release or self._commit_on_show:  # keyboard flow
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
            # appears NOW, but takes focus only after the game got the whole pause key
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
        self._pauser.pause()  # the game still has focus: the key reaches it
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
            # wait for focus to return to the game before unpausing
            QTimer.singleShot(self._focus_delay_ms, self._pauser.resume)

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
