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
    REVERSE = "reverse"


_BUTTON_ACTIONS = {0: NavAction.CONFIRM, 1: NavAction.BACK, 2: NavAction.SORT,
                   3: NavAction.REVEAL_ALL, 4: NavAction.PREV_TAB, 5: NavAction.NEXT_TAB,
                   7: NavAction.REVERSE}
# eixo → (ação negativa, ação positiva)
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
    """Combina ComboTracker + NavMapper sem vazar navegação dos botões do combo.

    A ação de navegação de um botão que faz parte do combo só sai quando ele é
    solto sem que o combo tenha se completado (evita, p.ex., "revelar secretas"
    ao fechar o painel com Select + ▲ apertados fora de ordem).
    """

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


class GamepadWatcher(QObject):
    combo_pressed = Signal()
    nav = Signal(object)
    raw = Signal(object)
    _hold = Signal(object)  # NavAction vertical segurada, ou None ao soltar

    def __init__(self, combo: list[int], pattern: str = "/dev/input/js*", scan_ms: int = 2000,
                 repeat_delay_ms: int = 350, repeat_ms: int = 60) -> None:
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
        self._on_hold(None)

    def _on_hold(self, action) -> None:
        self._held_action = action
        self._repeat.stop()
        self._repeat_delay.stop()
        if action is not None:
            self._repeat_delay.start()

    def _on_repeat(self) -> None:
        if self._held_action is not None and self.nav_enabled:
            self.nav.emit(self._held_action)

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
        gate = ComboGate(self._combo)
        combo_seen = list(self._combo)
        held = None
        try:
            with open(path, "rb", buffering=0) as fd:
                while self._running:
                    data = fd.read(_SIZE)
                    if not data or len(data) < _SIZE:
                        break
                    if self._combo != combo_seen:
                        combo_seen = list(self._combo)
                        gate.set_combo(combo_seen)
                    for ev in parse_js(data):
                        self.raw.emit(ev)
                        fired, actions = gate.feed(ev)
                        if fired:
                            self.combo_pressed.emit()
                        if self.nav_enabled:
                            for action in actions:
                                self.nav.emit(action)
                        now_held = gate.mapper.held_vertical()
                        if now_held is not held:
                            held = now_held
                            self._hold.emit(held)
        except OSError:
            pass
        finally:
            with self._lock:
                self._active.discard(path)
