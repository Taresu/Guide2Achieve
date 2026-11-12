"""Captura exclusiva do controle (EVIOCGRAB) enquanto o painel está aberto.

O jogo (Proton/winedevice) lê o controle por /dev/input/eventN — o mesmo dispositivo por
trás do /dev/input/jsN. Com EVIOCGRAB só o nosso processo recebe os eventos; o jsN também
fica mudo, então lemos o evdev e traduzimos para os mesmos índices do joystick (via
JSIOCGBTNMAP/JSIOCGAXMAP), reaproveitando ComboGate/NavMapper.
"""

from __future__ import annotations

import array
import fcntl
import glob
import os
import select
import struct

from guide2achieve.ui.gamepad import JsEvent

EVIOCGRAB = 0x40044590
JSIOCGBUTTONS = 0x80016A12
JSIOCGAXES = 0x80016A11
JSIOCGBTNMAP = 0x84006A34
JSIOCGAXMAP = 0x80406A32
EVIOCGABS_BASE = 0x80184540
EV_KEY, EV_ABS = 0x01, 0x03

_EVENT = "llHHi"
_EVENT_SIZE = struct.calcsize(_EVENT)


def parse_input_events(data: bytes) -> list[tuple[int, int, int]]:
    out = []
    for off in range(0, len(data) - _EVENT_SIZE + 1, _EVENT_SIZE):
        _s, _us, typ, code, value = struct.unpack_from(_EVENT, data, off)
        out.append((typ, code, value))
    return out


class EvdevTranslator:
    def __init__(self, btnmap: list[int], axmap: list[int], absinfo: dict[int, tuple[int, int]]) -> None:
        self._btn = {code: i for i, code in enumerate(btnmap)}
        self._ax = {code: i for i, code in enumerate(axmap)}
        self._abs = absinfo

    def translate(self, typ: int, code: int, value: int) -> JsEvent | None:
        if typ == EV_KEY and code in self._btn and value in (0, 1):
            return JsEvent("button", self._btn[code], value)
        if typ == EV_ABS and code in self._ax:
            lo, hi = self._abs.get(code, (-32768, 32767))
            center, half = (lo + hi) / 2, (hi - lo) / 2 or 1
            scaled = int(round((value - center) * 32767 / half))
            return JsEvent("axis", self._ax[code], max(-32767, min(32767, scaled)))
        return None


def event_node_for_js(js_path: str) -> str | None:
    name = os.path.basename(js_path)
    nodes = sorted(glob.glob(f"/sys/class/input/{name}/device/event*"))
    return f"/dev/input/{os.path.basename(nodes[0])}" if nodes else None


def read_joystick_maps(js_path: str) -> tuple[list[int], list[int]]:
    fd = os.open(js_path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        nb = array.array("B", [0])
        na = array.array("B", [0])
        fcntl.ioctl(fd, JSIOCGBUTTONS, nb, True)
        fcntl.ioctl(fd, JSIOCGAXES, na, True)
        bm = array.array("H", [0] * 512)
        am = array.array("B", [0] * 64)
        fcntl.ioctl(fd, JSIOCGBTNMAP, bm, True)
        fcntl.ioctl(fd, JSIOCGAXMAP, am, True)
        return list(bm[:nb[0]]), list(am[:na[0]])
    finally:
        os.close(fd)


class EvdevGrab:
    """Agarra o evdev de um jsN; `read()` devolve JsEvent já traduzidos."""

    def __init__(self, js_path: str) -> None:
        self._js = js_path
        self._fd: int | None = None
        self._tr: EvdevTranslator | None = None

    def start(self) -> bool:
        node = event_node_for_js(self._js)
        if node is None:
            return False
        try:
            btnmap, axmap = read_joystick_maps(self._js)
            fd = os.open(node, os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            return False
        try:
            absinfo = {}
            for code in axmap:
                buf = array.array("i", [0] * 6)
                fcntl.ioctl(fd, EVIOCGABS_BASE + code, buf, True)
                absinfo[code] = (buf[1], buf[2])
            fcntl.ioctl(fd, EVIOCGRAB, 1)
        except OSError:
            os.close(fd)
            return False
        self._fd = fd
        self._tr = EvdevTranslator(btnmap, axmap, absinfo)
        return True

    def read(self, timeout: float) -> list[JsEvent]:
        if self._fd is None:
            return []
        ready, _, _ = select.select([self._fd], [], [], timeout)
        if not ready:
            return []
        try:
            data = os.read(self._fd, _EVENT_SIZE * 64)
        except BlockingIOError:
            return []
        if not data:
            raise OSError("dispositivo removido")
        events = (self._tr.translate(*e) for e in parse_input_events(data))
        return [e for e in events if e is not None]

    def release(self) -> None:
        if self._fd is None:
            return
        try:
            fcntl.ioctl(self._fd, EVIOCGRAB, 0)
        except OSError:
            pass
        os.close(self._fd)
        self._fd = None
