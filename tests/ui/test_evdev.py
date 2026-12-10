import struct

import pytest

pytest.importorskip("fcntl")  # evdev is Linux-only

from guide2achieve.ui.evdev import EvdevTranslator, parse_input_events
from guide2achieve.ui.gamepad import JsEvent

BTNMAP = [0x130, 0x131, 0x133, 0x134, 0x136, 0x137, 0x13a, 0x13b, 0x13c, 0x13d, 0x13e]
AXMAP = [0x0, 0x1, 0x2, 0x3, 0x4, 0x5, 0x10, 0x11]
ABS = {0x0: (-32768, 32767), 0x1: (-32768, 32767), 0x2: (0, 255), 0x3: (-32768, 32767),
       0x4: (-32768, 32767), 0x5: (0, 255), 0x10: (-1, 1), 0x11: (-1, 1)}


def raw(typ, code, value):
    return struct.pack("llHHi", 0, 0, typ, code, value)


def test_parse_input_events_ignores_partial():
    data = raw(1, 0x130, 1) + raw(0, 0, 0) + b"\x00\x01"
    assert parse_input_events(data) == [(1, 0x130, 1), (0, 0, 0)]


def test_translator_buttons_by_joystick_map():
    t = EvdevTranslator(BTNMAP, AXMAP, ABS)
    assert t.translate(1, 0x13a, 1) == JsEvent("button", 6, 1)   # Select
    assert t.translate(1, 0x13d, 0) == JsEvent("button", 9, 0)   # L3 solto
    assert t.translate(1, 0x130, 2) is None                      # autorepeat
    assert t.translate(1, 0x2ff, 1) is None                      # unknown button
    assert t.translate(0, 0, 0) is None                          # SYN


def test_translator_scales_axes_like_joydev():
    t = EvdevTranslator(BTNMAP, AXMAP, ABS)
    assert t.translate(3, 0x11, 1) == JsEvent("axis", 7, 32767)  # D-pad baixo
    assert t.translate(3, 0x11, -1) == JsEvent("axis", 7, -32767)
    assert t.translate(3, 0x10, 0) == JsEvent("axis", 6, 0)
    assert t.translate(3, 0x1, -32768).value == -32767
    assert abs(t.translate(3, 0x2, 128).value) < 300            # gatilho no meio ≈ 0
