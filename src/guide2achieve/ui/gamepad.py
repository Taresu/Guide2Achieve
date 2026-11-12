"""Entrada pelo controle via API de joystick do Linux (/dev/input/js*) — spec §9.

Índices por posição (mapeamento xpad): 0 baixo, 1 direita, 2 esquerda, 3 cima,
4 LB, 5 RB, 6 Select/Back, 7 Start, 8 Guide. D-pad = eixos 6/7; analógico esquerdo = 0/1.
"""

from __future__ import annotations

import glob
import struct
import threading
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

    def feed(self, ev: JsEvent) -> bool:
        if ev.kind != "button":
            return False
        if not ev.value:
            self._held.discard(ev.number)
            return False
        if ev.number in self._held:
            return False  # repetição sem soltar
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


_BUTTON_ACTIONS = {0: NavAction.CONFIRM, 1: NavAction.BACK, 2: NavAction.SORT,
                   3: NavAction.REVEAL_ALL, 4: NavAction.PREV_TAB, 5: NavAction.NEXT_TAB}
# eixo → (ação negativa, ação positiva)
_AXIS_ACTIONS = {6: (NavAction.LEFT, NavAction.RIGHT), 0: (NavAction.LEFT, NavAction.RIGHT),
                 7: (NavAction.UP, NavAction.DOWN), 1: (NavAction.UP, NavAction.DOWN)}


class NavMapper:
    def __init__(self) -> None:
        self._engaged: set[int] = set()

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
            return [pair[1] if ev.value > 0 else pair[0]]
        return []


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


class GamepadWatcher(QObject):
    combo_pressed = Signal()
    nav = Signal(object)
    raw = Signal(object)

    def __init__(self, combo: list[int], pattern: str = "/dev/input/js*", scan_ms: int = 2000) -> None:
        super().__init__()
        self._combo = list(combo)
        self._pattern = pattern
        self._active: set[str] = set()
        self._lock = threading.Lock()
        self._running = False
        self.nav_enabled = False
        self._timer = QTimer(self)
        self._timer.setInterval(scan_ms)
        self._timer.timeout.connect(self._scan)

    def start(self) -> None:
        self._running = True
        self._scan()
        self._timer.start()

    def stop(self) -> None:
        self._running = False
        self._timer.stop()

    def set_combo(self, combo: list[int]) -> None:
        self._combo = list(combo)

    def active_devices(self) -> list[str]:
        with self._lock:
            return sorted(self._active)

    def _scan(self) -> None:
        for path in glob.glob(self._pattern):
            with self._lock:
                if path in self._active:
                    continue
                self._active.add(path)
            threading.Thread(target=self._read, args=(path,), daemon=True,
                             name=f"g2a-{path.rsplit('/', 1)[-1]}").start()

    def _read(self, path: str) -> None:
        tracker = ComboTracker(self._combo)
        mapper = NavMapper()
        combo_seen = list(self._combo)
        try:
            with open(path, "rb", buffering=0) as fd:
                while self._running:
                    data = fd.read(_SIZE)
                    if not data or len(data) < _SIZE:
                        break
                    if self._combo != combo_seen:
                        combo_seen = list(self._combo)
                        tracker.set_combo(combo_seen)
                    for ev in parse_js(data):
                        self.raw.emit(ev)
                        if tracker.feed(ev):
                            self.combo_pressed.emit()
                            continue
                        if self.nav_enabled:
                            for action in mapper.feed(ev):
                                self.nav.emit(action)
                        else:
                            mapper.feed(ev)
        except OSError:
            pass
        finally:
            with self._lock:
                self._active.discard(path)
