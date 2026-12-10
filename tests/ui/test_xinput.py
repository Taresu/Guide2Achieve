from guide2achieve.ui.gamepad import ComboGate, GamepadWatcher, JsEvent, NavAction, NavMapper
from guide2achieve.ui.xinput import XInputSource, XState, diff_states

A, B, Y, BACK, START = 0x1000, 0x2000, 0x8000, 0x0020, 0x0010
DPAD_UP, DPAD_DOWN, DPAD_LEFT = 0x0001, 0x0002, 0x0004


def test_buttons_map_to_xpad_indices():
    assert diff_states(XState(), XState(buttons=A | Y)) == [JsEvent("button", 0, 1), JsEvent("button", 3, 1)]
    assert diff_states(XState(buttons=A | Y), XState(buttons=Y)) == [JsEvent("button", 0, 0)]
    assert diff_states(XState(), XState(buttons=BACK | START)) == [
        JsEvent("button", 6, 1), JsEvent("button", 7, 1)]


def test_dpad_becomes_axes_6_and_7():
    assert diff_states(XState(), XState(buttons=DPAD_DOWN)) == [JsEvent("axis", 7, 32767)]
    assert diff_states(XState(), XState(buttons=DPAD_UP | DPAD_LEFT)) == [
        JsEvent("axis", 6, -32767), JsEvent("axis", 7, -32767)]
    assert diff_states(XState(buttons=DPAD_DOWN), XState()) == [JsEvent("axis", 7, 0)]


def test_stick_y_is_flipped_like_linux_joystick():
    # XInput: up = positive; jsN: up = negative
    assert diff_states(XState(), XState(ly=32767)) == [JsEvent("axis", 1, -32767)]
    assert diff_states(XState(), XState(ly=-32768)) == [JsEvent("axis", 1, 32767)]
    assert diff_states(XState(), XState(lx=-32768)) == [JsEvent("axis", 0, -32767)]


def test_triggers_span_full_axis_range():
    assert diff_states(XState(), XState(rt=255)) == [JsEvent("axis", 5, 32767)]
    assert diff_states(XState(rt=255), XState()) == [JsEvent("axis", 5, -32767)]


def test_events_drive_existing_navigation_and_combo():
    m = NavMapper()
    evs = diff_states(XState(), XState(buttons=DPAD_DOWN))
    assert [a for e in evs for a in m.feed(e)] == [NavAction.DOWN]
    gate = ComboGate([6, 3])  # Back + Y, the default combo
    fired = [gate.feed(e)[0] for e in diff_states(XState(), XState(buttons=BACK))]
    fired += [gate.feed(e)[0] for e in diff_states(XState(buttons=BACK), XState(buttons=BACK | Y))]
    assert fired == [False, True]


class FakePads:
    def __init__(self, states):
        self.states = states  # index → list of XState (None = disconnected)

    def __call__(self, index):
        seq = self.states.get(index)
        if not seq:
            return None
        return seq.pop(0) if len(seq) > 1 else seq[0]


def test_source_lists_connected_pads_only():
    src = XInputSource(FakePads({1: [XState()], 3: [XState()]}), poll_s=0)
    assert src.devices() == ["xinput:1", "xinput:3"]
    assert XInputSource(lambda i: None, poll_s=0).devices() == []


def test_source_skips_buttons_held_at_connect_and_ends_on_disconnect():
    held = XState(buttons=A)
    pads = FakePads({0: [held, held, XState(), XState(buttons=B)]})
    seen = []
    for batch in XInputSource(pads, poll_s=0).read("xinput:0", lambda: len(seen) < 2):
        seen.append(batch)
    assert seen == [[JsEvent("button", 0, 0)], [JsEvent("button", 1, 1)]]

    gone = FakePads({0: [XState()]})
    src = XInputSource(gone, poll_s=0)
    gone.states[0] = [XState(), None]
    assert list(src.read("xinput:0", lambda: True)) == []


def test_watcher_reads_from_source_without_grab(qtbot):
    # 1st state: the scan's poll; 2nd: the reader's baseline; then Back and Back+Y
    pads = FakePads({0: [XState(), XState(), XState(buttons=BACK), XState(buttons=BACK | Y)]})
    w = GamepadWatcher([6, 3], source=XInputSource(pads, poll_s=0.001), scan_ms=50)
    assert w._grab_factory is None
    with qtbot.waitSignal(w.combo_pressed, timeout=2000):
        w.start()
    w.stop()


def test_default_source_by_platform():
    from guide2achieve.ui.gamepad import JsSource, default_source

    assert isinstance(default_source("linux"), JsSource)
    src = default_source("win32")
    assert isinstance(src, XInputSource) and src.devices() == []  # no controllers connected
