from guide2achieve.ui.combo_dialog import ComboDialog
from guide2achieve.ui.gamepad import GamepadWatcher, JsEvent


def test_combo_dialog_records(qtbot):
    w = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    dlg = ComboDialog(w, timeout_ms=2000)
    qtbot.addWidget(dlg)
    with qtbot.waitSignal(dlg.recorded) as sig:
        for e in (JsEvent("button", 6, 1), JsEvent("button", 2, 1), JsEvent("button", 2, 0), JsEvent("button", 6, 0)):
            w.raw.emit(e)
    assert sig.args[0] == [2, 6]
    assert "Shortcut recorded" in dlg.status_text()


def test_combo_dialog_timeout_does_not_emit(qtbot):
    w = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    dlg = ComboDialog(w, timeout_ms=100)
    qtbot.addWidget(dlg)
    got = []
    dlg.recorded.connect(got.append)
    w.raw.emit(JsEvent("button", 6, 1))
    w.raw.emit(JsEvent("button", 6, 0))  # a single button: ignored
    qtbot.waitUntil(lambda: "No combination detected" in dlg.status_text(), timeout=2000)
    assert got == []
