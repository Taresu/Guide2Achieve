"""Startup message boxes that come to the front.

At startup there is no other window of ours: a parentless box can open behind the terminal
or the window that was active, and on Windows it has no clear taskbar entry, so the app
looks like it did nothing while it waits for an answer.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from guide2achieve.ui.winfocus import force_foreground


def show_notice(title: str, text: str, warning: bool = False) -> None:
    icon = QMessageBox.Warning if warning else QMessageBox.Information
    box = QMessageBox(icon, title, text, QMessageBox.Ok)
    box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
    box.show()
    box.raise_()
    box.activateWindow()
    force_foreground(int(box.winId()))  # Windows: activateWindow alone only flashes the taskbar
    box.exec()
