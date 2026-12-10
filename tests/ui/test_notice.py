from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from guide2achieve.ui import notice


def _capture(monkeypatch):
    seen = {}

    def fake_exec(box):
        seen["box"] = box
        seen["visible"] = box.isVisible()
        return QMessageBox.Ok

    monkeypatch.setattr(QMessageBox, "exec", fake_exec)
    monkeypatch.setattr(notice, "force_foreground", lambda hwnd: seen.setdefault("hwnd", hwnd))
    return seen


def test_startup_notice_comes_to_the_front(qtbot, monkeypatch):
    seen = _capture(monkeypatch)
    notice.show_notice("Title", "Text")
    box = seen["box"]
    assert box.windowFlags() & Qt.WindowStaysOnTopHint
    assert seen["visible"]
    assert seen["hwnd"] == int(box.winId())
    assert (box.windowTitle(), box.text(), box.icon()) == ("Title", "Text", QMessageBox.Information)


def test_startup_warning_uses_warning_icon(qtbot, monkeypatch):
    seen = _capture(monkeypatch)
    notice.show_notice("Title", "Text", warning=True)
    assert seen["box"].icon() == QMessageBox.Warning
