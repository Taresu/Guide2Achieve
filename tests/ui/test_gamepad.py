import os
import struct

from guide2achieve.ui.gamepad import (
    ComboRecorder, ComboTracker, GamepadWatcher, JsEvent, NavAction, NavMapper, parse_js,
)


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
    assert t.feed(ev("button", 3, 1)) is False  # repetição sem soltar não dispara
    t.feed(ev("button", 3, 0))
    assert t.feed(ev("button", 3, 1)) is True   # soltou e apertou de novo com Select seguro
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
    assert m.feed(ev("axis", 3, 32767)) == []  # analógico direito ignorado


def test_recorder_requires_two_buttons():
    r = ComboRecorder()
    assert r.feed(ev("button", 6, 1)) is None and r.feed(ev("button", 6, 0)) is None
    for e in (ev("button", 6, 1), ev("button", 2, 1), ev("button", 2, 0)):
        assert r.feed(e) is None
    assert r.feed(ev("button", 6, 0)) == [2, 6]
    assert r.feed(ev("axis", 7, 32767)) is None


def _write(fd, *events):
    os.write(fd, b"".join(raw(0, v, 0x01, n) for n, v in events))


def test_watcher_drops_dead_device_and_picks_up_new_one(qtbot, tmp_path):
    js0 = tmp_path / "js0"
    os.mkfifo(js0)
    w = GamepadWatcher([6, 3], pattern=str(tmp_path / "js*"), scan_ms=100)
    w.start()
    fd = os.open(js0, os.O_WRONLY)  # bloqueia até a thread do watcher abrir para leitura
    with qtbot.waitSignal(w.combo_pressed, timeout=3000):
        _write(fd, (6, 1), (3, 1))
    js0.unlink()  # some do glob antes do EOF (evita reabrir o FIFO na varredura)
    os.close(fd)  # EOF → dispositivo removido
    qtbot.waitUntil(lambda: w.active_devices() == [], timeout=3000)

    js1 = tmp_path / "js1"
    os.mkfifo(js1)
    # a varredura roda num QTimer: deixa o loop do Qt achar o js1 antes de bloquear no open
    qtbot.waitUntil(lambda: str(js1) in w.active_devices(), timeout=3000)
    fd = os.open(js1, os.O_WRONLY)
    with qtbot.waitSignal(w.combo_pressed, timeout=3000):
        _write(fd, (6, 1), (3, 1))
    os.close(fd)
    w.stop()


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
