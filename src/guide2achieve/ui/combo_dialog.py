"""Diálogo para gravar a combinação do controle que abre o painel (spec §9)."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout

from guide2achieve import strings
from guide2achieve.ui.gamepad import ComboRecorder, GamepadWatcher


class ComboDialog(QDialog):
    recorded = Signal(list)

    def __init__(self, watcher: GamepadWatcher, timeout_ms: int = 10000) -> None:
        super().__init__(None, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setWindowTitle(strings.COMBO_TITLE)
        self._watcher = watcher
        self._recorder = ComboRecorder()
        self._done = False
        lay = QVBoxLayout(self)
        prompt = QLabel(strings.COMBO_PROMPT)
        prompt.setWordWrap(True)
        self._status = QLabel("")
        lay.addWidget(prompt)
        lay.addWidget(self._status)
        self.resize(420, 120)
        watcher.raw.connect(self._on_event)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_timeout)
        self._timer.start(timeout_ms)

    def status_text(self) -> str:
        return self._status.text()

    def _finish(self, text: str) -> None:
        self._done = True
        self._timer.stop()
        self._watcher.raw.disconnect(self._on_event)
        self._status.setText(text)
        QTimer.singleShot(1000, self.accept)

    def _on_event(self, ev) -> None:
        if self._done:
            return
        combo = self._recorder.feed(ev)
        if combo:
            self._finish(strings.COMBO_DONE)
            self.recorded.emit(combo)

    def _on_timeout(self) -> None:
        if not self._done:
            self._finish(strings.COMBO_TIMEOUT)
