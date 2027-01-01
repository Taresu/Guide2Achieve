import pytest
from PySide6.QtCore import QObject, Signal

from guide2achieve.ui.gamepad import JsEvent
from guide2achieve.ui.hold_close import HoldToClose


class Pad(QObject):
    raw = Signal(object)


@pytest.fixture
def h(qtbot):
    hold = HoldToClose(hold_s=0.2, keyboard=False)
    yield hold
    hold.stop()


def test_completes_after_holding(qtbot, h):
    with qtbot.waitSignal(h.completed, timeout=1000):
        h.press("pad")


def test_release_cancels_and_resets_the_ring(qtbot, h):
    seen = []
    h.progress.connect(seen.append)
    h.press("pad")
    qtbot.wait(80)
    h.release("pad")
    with qtbot.assertNotEmitted(h.completed, wait=400):
        pass
    assert max(seen) > 0 and seen[-1] == 0.0


def test_key_repeat_does_not_restart(qtbot, h):
    """X11 repeats a held key as release + press."""
    done = []
    h.completed.connect(lambda: done.append(1))
    h.press("esc")
    for _ in range(15):
        qtbot.wait(20)
        h.release("esc")
        h.press("esc")
    assert done == [1]


def test_only_button_1_counts(qtbot, h):
    pad = Pad()
    h.start(pad.raw)
    pad.raw.emit(JsEvent("button", 0, 1))
    with qtbot.assertNotEmitted(h.completed, wait=400):
        pass
    with qtbot.waitSignal(h.completed, timeout=1000):
        pad.raw.emit(JsEvent("button", 1, 1))


def test_stop_disconnects(qtbot, h):
    pad = Pad()
    h.start(pad.raw)
    h.stop()
    pad.raw.emit(JsEvent("button", 1, 1))
    with qtbot.assertNotEmitted(h.completed, wait=400):
        pass
