"""Carrega ícones de conquista em segundo plano (IconCache) e avisa quando ficam prontos."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QPixmap


class IconLoader(QObject):
    ready = Signal()
    _done = Signal(str, str)

    def __init__(self, icons, size: int = 48) -> None:
        super().__init__()
        self._icons = icons
        self._size = size
        self._pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="g2a-icons")
        self._pix: dict[tuple[int, str], QPixmap | None] = {}
        self._done.connect(self._on_done)

    def get(self, appid: int, icon: str) -> QPixmap | None:
        if not icon:
            return None
        key = (appid, icon)
        if key not in self._pix:
            self._pix[key] = None
            self._pool.submit(self._load, appid, icon)
        return self._pix[key]

    def _load(self, appid: int, icon: str) -> None:
        try:
            path = self._icons.path_for(appid, icon)
        except Exception:
            path = None
        if path is not None:
            self._done.emit(f"{appid}|{icon}", str(path))

    def _on_done(self, key: str, path: str) -> None:
        appid, icon = key.split("|", 1)
        pm = QPixmap(path)
        if not pm.isNull():
            self._pix[(int(appid), icon)] = pm.scaled(self._size, self._size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.ready.emit()
