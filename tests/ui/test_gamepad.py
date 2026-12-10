import os
import struct

import pytest


from guide2achieve.ui.gamepad import (
    ComboRecorder, ComboTracker, GamepadWatcher, JsEvent, NavAction, NavMapper, parse_js,
)

needs_fifo = pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes are POSIX-only")


def ev(kind, n, v):
    return JsEvent(kind, n, v)


def raw(t, v, typ, n):
    return struct.pack("IhBB", t, v, typ, n)


def test_parse_skips_init_and_partial():
    data = raw(1, 1, 0x81, 0) + raw(2, 1, 0x01, 3) + raw(3, -32767, 0x02, 7) + b"\x00\x01"
    assert parse_js(data) == [ev("button", 3, 1), ev("axis", 7, -32767)]


def test_combo_tracker_fires_once_on_completion():
    t = ComboTracker([6, 3])
    assert t.feed(ev("button", 3, 1)) is False and t.feed(ev("button", 3, 0)) is False
    assert t.feed(ev("button", 6, 1)) is False and t.feed(ev("button", 3, 1)) is True
    assert t.feed(ev("button", 3, 1)) is False  # repeat without release doesn't fire
    t.feed(ev("button", 3, 0))
    assert t.feed(ev("button", 3, 1)) is True   # released and pressed again with Select held
    t.set_combo([2, 6])
    t.feed(ev("button", 3, 0))
    assert t.feed(ev("button", 2, 1)) is True


def test_nav_mapper_buttons_and_axis_hysteresis():
    m = NavMapper()
    assert m.feed(ev("button", 0, 1)) == [NavAction.CONFIRM] and m.feed(ev("button", 0, 0)) == []
    assert [m.feed(ev("button", b, 1)) for b in (1, 2, 3, 4, 5)] == [
        [NavAction.BACK], [NavAction.SORT], [NavAction.REVEAL_ALL], [NavAction.PREV_TAB], [NavAction.NEXT_TAB]]
    assert m.feed(ev("axis", 7, 32767)) == [NavAction.DOWN]
    assert m.feed(ev("axis", 7, 30000)) == []
    assert m.feed(ev("axis", 7, 0)) == [] and m.feed(ev("axis", 1, -20000)) == [NavAction.UP]
    assert m.feed(ev("axis", 6, -32767)) == [NavAction.LEFT] and m.feed(ev("axis", 0, 20000)) == [NavAction.RIGHT]
    assert m.feed(ev("axis", 3, 32767)) == []  # right stick ignored


def test_recorder_requires_two_buttons():
    r = ComboRecorder()
    assert r.feed(ev("button", 6, 1)) is None and r.feed(ev("button", 6, 0)) is None
    for e in (ev("button", 6, 1), ev("button", 2, 1), ev("button", 2, 0)):
        assert r.feed(e) is None
    assert r.feed(ev("button", 6, 0)) == [2, 6]
    assert r.feed(ev("axis", 7, 32767)) is None


def _write(fd, *events):
    os.write(fd, b"".join(raw(0, v, 0x01, n) for n, v in events))


@needs_fifo
def test_watcher_drops_dead_device_and_picks_up_new_one(qtbot, tmp_path):
    js0 = tmp_path / "js0"
    os.mkfifo(js0)
    w = GamepadWatcher([6, 3], pattern=str(tmp_path / "js*"), scan_ms=100)
    w.start()
    fd = os.open(js0, os.O_WRONLY)  # blocks until the watcher thread opens it for reading
    with qtbot.waitSignal(w.combo_pressed, timeout=3000):
        _write(fd, (6, 1), (3, 1))
    js0.unlink()  # disappears from the glob before EOF (avoids reopening the FIFO on the scan)
    os.close(fd)  # EOF → dispositivo removido
    qtbot.waitUntil(lambda: w.active_devices() == [], timeout=3000)

    js1 = tmp_path / "js1"
    os.mkfifo(js1)
    # the scan runs on a QTimer: let Qt's loop find js1 before blocking on open
    qtbot.waitUntil(lambda: str(js1) in w.active_devices(), timeout=3000)
    fd = os.open(js1, os.O_WRONLY)
    with qtbot.waitSignal(w.combo_pressed, timeout=3000):
        _write(fd, (6, 1), (3, 1))
    os.close(fd)
    w.stop()


@needs_fifo
def test_nav_only_when_enabled(qtbot, tmp_path):
    js0 = tmp_path / "js0"
    os.mkfifo(js0)
    w = GamepadWatcher([6, 3], pattern=str(tmp_path / "js*"), scan_ms=100)
    got = []
    w.nav.connect(got.append)
    w.start()
    fd = os.open(js0, os.O_WRONLY)
    with qtbot.waitSignal(w.raw, timeout=3000):
        _write(fd, (0, 1))
    qtbot.wait(100)
    assert got == []
    w.nav_enabled = True
    with qtbot.waitSignal(w.nav, timeout=3000):
        _write(fd, (0, 0), (0, 1))
    assert got == [NavAction.CONFIRM]
    os.close(fd)
    w.stop()


def test_combo_gate_drops_nav_of_combo_buttons_when_combo_completes():
    from guide2achieve.ui.gamepad import ComboGate

    g = ComboGate([6, 3])
    # ▲ (3) arrives a few ms before Select (6): must not become REVEAL_ALL
    assert g.feed(ev("button", 3, 1)) == (False, [])
    assert g.feed(ev("button", 6, 1)) == (True, [])
    assert g.feed(ev("button", 3, 0)) == (False, [])
    assert g.feed(ev("button", 6, 0)) == (False, [])


def test_combo_gate_emits_combo_button_nav_on_release_when_alone():
    from guide2achieve.ui.gamepad import ComboGate

    g = ComboGate([6, 3])
    assert g.feed(ev("button", 3, 1)) == (False, [])
    assert g.feed(ev("button", 3, 0)) == (False, [NavAction.REVEAL_ALL])
    assert g.feed(ev("button", 0, 1)) == (False, [NavAction.CONFIRM])  # fora do combo: imediato


def test_nav_mapper_reports_held_vertical():
    m = NavMapper()
    m.feed(ev("axis", 7, 32767))
    assert m.held_vertical() is NavAction.DOWN
    m.feed(ev("axis", 7, 0))
    assert m.held_vertical() is None
    m.feed(ev("axis", 1, -30000))
    assert m.held_vertical() is NavAction.UP


def test_watcher_repeats_held_direction(qtbot):
    w = GamepadWatcher([6, 3], pattern="/nonexistent/js*", repeat_delay_ms=100, repeat_ms=30)
    w.nav_enabled = True
    got = []
    w.nav.connect(got.append)
    w._hold.emit(NavAction.DOWN)
    qtbot.wait(300)
    w._hold.emit(None)
    n = len(got)
    assert n >= 3 and set(got) == {NavAction.DOWN}
    qtbot.wait(150)
    assert len(got) == n  # parou ao soltar


def test_start_button_maps_to_reverse():
    assert NavMapper().feed(ev("button", 7, 1)) == [NavAction.REVERSE]


class FakeGrab:
    instances = []

    def __init__(self, js_path):
        self.js_path = js_path
        self.queue = []
        self.released = False
        FakeGrab.instances.append(self)

    def start(self):
        return True

    def read(self, timeout):
        import time
        if self.queue:
            return [self.queue.pop(0)]
        time.sleep(min(timeout, 0.02))
        return []

    def release(self):
        self.released = True


@needs_fifo
def test_grab_while_panel_open_and_release_on_close(qtbot, tmp_path):
    FakeGrab.instances.clear()
    js0 = tmp_path / "js0"
    os.mkfifo(js0)
    w = GamepadWatcher([6, 3], pattern=str(tmp_path / "js*"), scan_ms=100, grab_factory=FakeGrab)
    got = []
    w.nav.connect(got.append)
    w.start()
    fd = os.open(js0, os.O_WRONLY)
    qtbot.waitUntil(lambda: str(js0) in w.active_devices(), timeout=2000)
    w.nav_enabled = True                       # panel opened, no button held → grab right away
    qtbot.waitUntil(lambda: len(FakeGrab.instances) == 1, timeout=2000)
    g = FakeGrab.instances[0]
    g.queue += [JsEvent("button", 0, 1), JsEvent("button", 0, 0)]
    qtbot.waitUntil(lambda: got == [NavAction.CONFIRM], timeout=2000)
    w.nav_enabled = False
    qtbot.waitUntil(lambda: g.released, timeout=2000)
    os.close(fd)
    w.stop()


@needs_fifo
def test_grab_waits_until_combo_buttons_released(qtbot, tmp_path):
    FakeGrab.instances.clear()
    js0 = tmp_path / "js0"
    os.mkfifo(js0)
    w = GamepadWatcher([6, 3], pattern=str(tmp_path / "js*"), scan_ms=100, grab_factory=FakeGrab)
    w.combo_pressed.connect(lambda: setattr(w, "nav_enabled", True))
    w.start()
    fd = os.open(js0, os.O_WRONLY)
    with qtbot.waitSignal(w.combo_pressed, timeout=2000):
        _write(fd, (6, 1), (3, 1))
    qtbot.wait(150)
    assert FakeGrab.instances == []             # still holding: no grab (avoids a stuck button in the game)
    _write(fd, (3, 0), (6, 0))
    qtbot.waitUntil(lambda: len(FakeGrab.instances) == 1, timeout=2000)
    w.nav_enabled = False
    os.close(fd)
    w.stop()


@needs_fifo
def test_nav_without_grab_never_grabs(qtbot, tmp_path):
    FakeGrab.instances.clear()
    js0 = tmp_path / "js0"
    os.mkfifo(js0)
    w = GamepadWatcher([6, 3], pattern=str(tmp_path / "js*"), scan_ms=100, grab_factory=FakeGrab)
    got = []
    w.nav.connect(got.append)
    w.start()
    fd = os.open(js0, os.O_WRONLY)
    qtbot.waitUntil(lambda: str(js0) in w.active_devices(), timeout=2000)
    w.set_nav(True, grab=False)
    with qtbot.waitSignal(w.nav, timeout=2000):
        _write(fd, (0, 1))
    qtbot.wait(100)
    assert FakeGrab.instances == [] and got == [NavAction.CONFIRM]
    w.set_nav(False)
    os.close(fd)
    w.stop()
