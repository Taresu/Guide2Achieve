"""Controller input.\n\nLinux: the joystick API (/dev/input/js*). Windows: XInput (ui/xinput.py), translated to the\nsame indices.\n\nIndices by position (xpad mapping): 0 bottom, 1 right, 2 left, 3 top,\n4 LB, 5 RB, 6 Select/Back, 7 Start, 8 Guide. D-pad = axes 6/7; left stick = 0/1.\n"""

from __future__ import annotations

import glob
import struct
import sys
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from PySide6.QtCore import QObject, QTimer, Signal

_FMT = "IhBB"
_SIZE = struct.calcsize(_FMT)
_INIT, _BUTTON, _AXIS = 0x80, 0x01, 0x02
AXIS_ON = 16000
AXIS_OFF = 8000


@dataclass(frozen=True)
class JsEvent:
    kind: Literal["button", "axis"]
    number: int
    value: int


def parse_js(data: bytes) -> list[JsEvent]:
    events = []
    for off in range(0, len(data) - _SIZE + 1, _SIZE):
        _t, value, typ, number = struct.unpack_from(_FMT, data, off)
        if typ & _INIT:
            continue
        if typ & _BUTTON:
            events.append(JsEvent("button", number, value))
        elif typ & _AXIS:
            events.append(JsEvent("axis", number, value))
    return events


class ComboTracker:
    def __init__(self, combo: list[int]) -> None:
        self._held: set[int] = set()
        self.set_combo(combo)

    def set_combo(self, combo: list[int]) -> None:
        self._combo = frozenset(combo)

    def held_buttons(self) -> set[int]:
        return set(self._held)

    def feed(self, ev: JsEvent) -> bool:
        if ev.kind != "button":
            return False
        if not ev.value:
            self._held.discard(ev.number)
            return False
        if ev.number in self._held:
            return False  # repeat without release
        self._held.add(ev.number)
        return ev.number in self._combo and self._combo <= self._held


class NavAction(Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    CONFIRM = "confirm"
    BACK = "back"
    PREV_TAB = "prev_tab"
    NEXT_TAB = "next_tab"
    SORT = "sort"
    REVEAL_ALL = "reveal_all"
    REVERSE = "reverse"


_BUTTON_ACTIONS = {0: NavAction.CONFIRM, 1: NavAction.BACK, 2: NavAction.SORT,
                   3: NavAction.REVEAL_ALL, 4: NavAction.PREV_TAB, 5: NavAction.NEXT_TAB,
                   7: NavAction.REVERSE}
# axis → (negative action, positive action)
_AXIS_ACTIONS = {6: (NavAction.LEFT, NavAction.RIGHT), 0: (NavAction.LEFT, NavAction.RIGHT),
                 7: (NavAction.UP, NavAction.DOWN), 1: (NavAction.UP, NavAction.DOWN)}


class NavMapper:
    def __init__(self) -> None:
        self._engaged: set[int] = set()
        self._dir: dict[int, NavAction] = {}

    def held_vertical(self) -> NavAction | None:
        for axis in (7, 1):
            if axis in self._engaged:
                return self._dir[axis]
        return None

    def feed(self, ev: JsEvent) -> list[NavAction]:
        if ev.kind == "button":
            action = _BUTTON_ACTIONS.get(ev.number)
            return [action] if action and ev.value else []
        pair = _AXIS_ACTIONS.get(ev.number)
        if pair is None:
            return []
        if abs(ev.value) < AXIS_OFF:
            self._engaged.discard(ev.number)
            return []
        if abs(ev.value) > AXIS_ON and ev.number not in self._engaged:
            self._engaged.add(ev.number)
            self._dir[ev.number] = pair[1] if ev.value > 0 else pair[0]
            return [self._dir[ev.number]]
        return []


class ComboGate:
    """Combines ComboTracker + NavMapper without leaking navigation from the combo buttons.\n\n    The navigation action of a button that is part of the combo only fires when it is\n    released without the combo completing (avoids, e.g., "reveal hidden"\n    when closing the panel with Select + ▲ pressed out of order).\n    """

    def __init__(self, combo: list[int]) -> None:
        self.tracker = ComboTracker(combo)
        self.mapper = NavMapper()
        self._combo = set(combo)
        self._pending: dict[int, list[NavAction]] = {}
        self._fired = False

    def set_combo(self, combo: list[int]) -> None:
        self.tracker.set_combo(combo)
        self._combo = set(combo)
        self._pending.clear()

    def feed(self, ev: JsEvent) -> tuple[bool, list[NavAction]]:
        fired = self.tracker.feed(ev)
        actions = self.mapper.feed(ev)
        if ev.kind != "button" or ev.number not in self._combo:
            return fired, ([] if fired else actions)
        if ev.value:
            if fired:
                self._fired = True
                self._pending.clear()
                return True, []
            self._pending[ev.number] = actions
            return False, []
        held = self._pending.pop(ev.number, [])
        if self._fired:
            if not any(b in self.tracker._held for b in self._combo):
                self._fired = False
            return False, []
        return False, held


class ComboRecorder:
    def __init__(self) -> None:
        self._held: set[int] = set()
        self._peak: set[int] = set()

    def feed(self, ev: JsEvent) -> list[int] | None:
        if ev.kind != "button":
            return None
        if ev.value:
            self._held.add(ev.number)
            if len(self._held) > len(self._peak):
                self._peak = set(self._held)
            return None
        self._held.discard(ev.number)
        if self._held:
            return None
        peak, self._peak = self._peak, set()
        return sorted(peak) if 2 <= len(peak) <= 4 else None


class JsSource:
    """Linux event source: one blocking reader per /dev/input/jsN."""

    def __init__(self, pattern: str = "/dev/input/js*") -> None:
        self.pattern = pattern

    def devices(self) -> list[str]:
        return glob.glob(self.pattern)

    def read(self, path: str, running: Callable[[], bool]) -> Iterator[list[JsEvent]]:
        with open(path, "rb", buffering=0) as fd:
            while running():
                data = fd.read(_SIZE)
                if not data or len(data) < _SIZE:
                    return
                yield parse_js(data)


def default_source(platform: str = sys.platform):
    if platform == "win32":
        from guide2achieve.ui.xinput import XInputSource

        return XInputSource()
    return JsSource()


class _Device:
    """State of one controller: a ComboGate shared by the js reader and the grabbed evdev."""

    def __init__(self, path: str, combo: list[int]) -> None:
        self.path = path
        self.gate = ComboGate(combo)
        self.combo_seen = list(combo)
        self.lock = threading.Lock()
        self.held_vertical = None
        self.grab = None
        self.grab_failed = False


_AUTO = object()


class GamepadWatcher(QObject):
    combo_pressed = Signal()
    nav = Signal(object)
    raw = Signal(object)
    _hold = Signal(object)  # vertical NavAction being held, or None on release

    def __init__(self, combo: list[int], pattern: str | None = None, scan_ms: int = 2000,
                 repeat_delay_ms: int = 350, repeat_ms: int = 60, grab_factory=_AUTO,
                 source=None) -> None:
        super().__init__()
        self._held_action = None
        self._repeat_ms = repeat_ms
        self._repeat = QTimer(self)
        self._repeat.timeout.connect(self._on_repeat)
        self._repeat_delay = QTimer(self)
        self._repeat_delay.setSingleShot(True)
        self._repeat_delay.setInterval(repeat_delay_ms)
        self._repeat_delay.timeout.connect(lambda: self._repeat.start(self._repeat_ms))
        self._hold.connect(self._on_hold)
        self._combo = list(combo)
        # an explicit `pattern` means the js reader (tests); otherwise the platform's source
        self._source = source or (JsSource(pattern) if pattern is not None else default_source())
        self._devices: dict[str, _Device] = {}
        self._lock = threading.Lock()
        self._running = False
        self._nav = False
        self._grab_on_nav = True
        if grab_factory is _AUTO:
            grab_factory = None  # only Linux has exclusive capture (EVIOCGRAB)
            if sys.platform.startswith("linux") and isinstance(self._source, JsSource):
                from guide2achieve.ui.evdev import EvdevGrab
                grab_factory = EvdevGrab
        self._grab_factory = grab_factory  # None = never grab
        self._timer = QTimer(self)
        self._timer.setInterval(scan_ms)
        self._timer.timeout.connect(self._scan)

    # ---- navigation + exclusive capture while the panel is open ----
    @property
    def nav_enabled(self) -> bool:
        return self._nav

    @nav_enabled.setter
    def nav_enabled(self, value: bool) -> None:
        self.set_nav(value, grab=True)

    def set_nav(self, enabled: bool, grab: bool = True) -> None:
        """Enables navigation. `grab=False` (Trophy Room, outside games) never grabs the controller."""
        self._nav = bool(enabled)
        self._grab_on_nav = bool(grab)
        if self._nav and grab:
            for dev in self._snapshot():
                self._maybe_grab(dev)  # if a button is held, the js reader grabs on release

    def _snapshot(self) -> list[_Device]:
        with self._lock:
            return list(self._devices.values())

    def _maybe_grab(self, dev: _Device) -> None:
        if not self._nav or not self._grab_on_nav or self._grab_factory is None:
            return
        with dev.lock:
            if dev.grab is not None or dev.grab_failed or dev.gate.tracker.held_buttons():
                return
            grab = self._grab_factory(dev.path)
            if not grab.start():
                dev.grab_failed = True  # no permission etc.: continue with js only (the game also receives input)
                return
            dev.grab = grab
        threading.Thread(target=self._read_grab, args=(dev, grab), daemon=True,
                         name=f"g2a-grab-{dev.path.rsplit('/', 1)[-1]}").start()

    def _read_grab(self, dev: _Device, grab) -> None:
        try:
            while self._running and self._nav and dev.grab is grab:
                for ev in grab.read(0.1):
                    self._process(dev, ev)
        except OSError:
            pass
        finally:
            grab.release()
            with dev.lock:
                if dev.grab is grab:
                    dev.grab = None

    def start(self) -> None:
        self._running = True
        self._scan()
        self._timer.start()

    def stop(self) -> None:
        self._running = False
        self._nav = False
        self._timer.stop()
        self._on_hold(None)

    def _on_hold(self, action) -> None:
        self._held_action = action
        self._repeat.stop()
        self._repeat_delay.stop()
        if action is not None:
            self._repeat_delay.start()

    def _on_repeat(self) -> None:
        if self._held_action is not None and self._nav:
            self.nav.emit(self._held_action)

    def set_combo(self, combo: list[int]) -> None:
        self._combo = list(combo)

    def active_devices(self) -> list[str]:
        with self._lock:
            return sorted(self._devices)

    def _scan(self) -> None:
        for path in self._source.devices():
            with self._lock:
                if path in self._devices:
                    continue
                dev = _Device(path, self._combo)
                self._devices[path] = dev
            threading.Thread(target=self._read, args=(dev,), daemon=True,
                             name=f"g2a-{path.rsplit('/', 1)[-1].replace(':', '')}").start()

    def _process(self, dev: _Device, ev: JsEvent) -> None:
        with dev.lock:
            if self._combo != dev.combo_seen:
                dev.combo_seen = list(self._combo)
                dev.gate.set_combo(dev.combo_seen)
            fired, actions = dev.gate.feed(ev)
            now_held = dev.gate.mapper.held_vertical()
            hold_changed = now_held is not dev.held_vertical
            dev.held_vertical = now_held
        self.raw.emit(ev)
        if fired:
            self.combo_pressed.emit()
        if self._nav:
            for action in actions:
                self.nav.emit(action)
        if hold_changed:
            self._hold.emit(now_held)

    def _read(self, dev: _Device) -> None:
        try:
            for events in self._source.read(dev.path, lambda: self._running):
                for ev in events:
                    self._process(dev, ev)
                self._maybe_grab(dev)  # combo released with the panel open → grab now
        except OSError:
            pass
        finally:
            with self._lock:
                self._devices.pop(dev.path, None)
