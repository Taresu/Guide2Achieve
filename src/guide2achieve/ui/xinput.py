"""Controller on Windows via XInput (ctypes, no dependencies), translated to jsN indices.

Windows has no joystick event stream like Linux's /dev/input/js*: XInput is polled. Each
poll becomes an `XState`, and the difference between two polls becomes the same `JsEvent`s
as the xpad mapping, so ComboGate/NavMapper are reused unchanged:
0 A, 1 B, 2 X, 3 Y, 4 LB, 5 RB, 6 Back, 7 Start, 9/10 stick clicks;
axes 0/1 left stick, 2 LT, 3/4 right stick, 5 RT, 6/7 D-pad.

There is no exclusive capture: the game keeps receiving the controller while the panel is open.
DirectInput controllers (e.g. a DualShock without Steam Input) don't show up in XInput.
"""

from __future__ import annotations

import ctypes
import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from guide2achieve.ui.gamepad import JsEvent

MAX_PADS = 4
POLL_S = 1 / 120
_SUCCESS = 0

_DPAD_UP, _DPAD_DOWN, _DPAD_LEFT, _DPAD_RIGHT = 0x0001, 0x0002, 0x0004, 0x0008
# XInput bit → xpad button index
_BUTTONS = {0x1000: 0, 0x2000: 1, 0x4000: 2, 0x8000: 3, 0x0100: 4, 0x0200: 5,
            0x0020: 6, 0x0010: 7, 0x0040: 9, 0x0080: 10}


@dataclass(frozen=True)
class XState:
    buttons: int = 0
    lt: int = 0
    rt: int = 0
    lx: int = 0
    ly: int = 0
    rx: int = 0
    ry: int = 0


def _flip(v: int) -> int:
    """XInput: positive Y is up; Linux joystick: positive is down."""
    return max(-32767, min(32767, -v))


def _trigger(v: int) -> int:
    return round(v * 65534 / 255) - 32767


def _dpad(buttons: int, neg: int, pos: int) -> int:
    return -32767 if buttons & neg else 32767 if buttons & pos else 0


def _axes(s: XState) -> dict[int, int]:
    return {0: max(-32767, s.lx), 1: _flip(s.ly), 2: _trigger(s.lt), 3: max(-32767, s.rx),
            4: _flip(s.ry), 5: _trigger(s.rt),
            6: _dpad(s.buttons, _DPAD_LEFT, _DPAD_RIGHT), 7: _dpad(s.buttons, _DPAD_UP, _DPAD_DOWN)}


def diff_states(prev: XState, cur: XState) -> list[JsEvent]:
    events = []
    changed = prev.buttons ^ cur.buttons
    for bit, number in _BUTTONS.items():
        if changed & bit:
            events.append(JsEvent("button", number, 1 if cur.buttons & bit else 0))
    before, after = _axes(prev), _axes(cur)
    for number, value in after.items():
        if value != before[number]:
            events.append(JsEvent("axis", number, value))
    return events


# ---- xinput1_4.dll access ----
class _Gamepad(ctypes.Structure):
    _fields_ = [("wButtons", ctypes.c_ushort), ("bLeftTrigger", ctypes.c_ubyte),
                ("bRightTrigger", ctypes.c_ubyte), ("sThumbLX", ctypes.c_short),
                ("sThumbLY", ctypes.c_short), ("sThumbRX", ctypes.c_short), ("sThumbRY", ctypes.c_short)]


class _State(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_uint), ("Gamepad", _Gamepad)]


GetState = Callable[[int], XState | None]


def _load_get_state() -> GetState | None:
    if sys.platform != "win32":
        return None
    for name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
        try:
            fn = ctypes.WinDLL(name).XInputGetState
            break
        except (OSError, AttributeError):
            continue
    else:
        return None

    def get_state(index: int) -> XState | None:
        st = _State()
        if fn(index, ctypes.byref(st)) != _SUCCESS:
            return None
        g = st.Gamepad
        return XState(g.wButtons, g.bLeftTrigger, g.bRightTrigger, g.sThumbLX, g.sThumbLY,
                      g.sThumbRX, g.sThumbRY)

    return get_state


class XInputSource:
    """Event source for GamepadWatcher: one "path" xinput:N per connected controller."""

    def __init__(self, get_state: GetState | None = None, poll_s: float = POLL_S) -> None:
        self._get = get_state if get_state is not None else _load_get_state()
        self._poll_s = poll_s

    def devices(self) -> list[str]:
        if self._get is None:
            return []
        return [f"xinput:{i}" for i in range(MAX_PADS) if self._get(i) is not None]

    def read(self, path: str, running: Callable[[], bool]) -> Iterator[list[JsEvent]]:
        index = int(path.rsplit(":", 1)[1])
        prev = self._get(index) if self._get else None
        # like Linux JS_EVENT_INIT events: buttons already held when connecting don't fire
        while prev is not None and running():
            time.sleep(self._poll_s)
            cur = self._get(index)
            if cur is None:
                return  # disconnected: the next scan finds it again
            if cur != prev:
                yield diff_states(prev, cur)
                prev = cur
