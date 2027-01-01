"""Shakes the controller when a trophy lands: force feedback on Linux, XInput on Windows.

Nothing is grabbed: the game keeps reading the controller, and its own rumble goes on.
"""

from __future__ import annotations

import logging
import os
import struct
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier

log = logging.getLogger(__name__)

EV_FF, FF_RUMBLE = 0x15, 0x50
EVIOCSFF, EVIOCRMFF = 0x40304580, 0x40044581


@dataclass(frozen=True)
class Force:
    strong: float  # the heavy, low motor
    weak: float    # the light, buzzing one
    ms: int


def _rise(ms: int, steps: int = 8) -> tuple[Force, ...]:
    """A tremble that grows step by step."""
    ks = [(i + 1) / steps for i in range(steps)]
    return tuple(Force(round(0.05 + 0.4 * k ** 2, 3), round(0.15 + 0.5 * k, 3), ms // steps) for k in ks)


_GOLD = BEATS[Tier.GOLD]
PATTERNS: dict[tuple[Tier, str], tuple[Force, ...]] = {
    (Tier.GOLD, "hit"): (Force(0.6, 0.4, 180),),
    # the card charges, then bursts: the last blow lands exactly on the explosion
    (Tier.GOLD, "finale"): (*_rise(round((_GOLD.burst - _GOLD.close) * 1000)), Force(1.0, 1.0, 420)),
}


def ff_rumble(strong: float, weak: float, ms: int) -> bytes:
    """struct ff_effect with a rumble; id -1 asks the kernel for a new slot."""
    return struct.pack("<HhHHHHH2xHH28x", FF_RUMBLE, -1, 0, 0, 0, ms, 0, int(strong * 65535), int(weak * 65535))


def _sleep_until(at: float) -> None:
    time.sleep(max(0.0, at - time.monotonic()))


def _drive_linux(js_path: str, pattern: tuple[Force, ...]) -> None:
    import fcntl

    from guide2achieve.ui.evdev import event_node_for_js

    node = event_node_for_js(js_path)
    if node is None:
        return
    fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
    try:
        at, previous = time.monotonic(), None
        for force in pattern:
            effect = bytearray(ff_rumble(force.strong, force.weak, force.ms + 30))  # overlaps: no gap between steps
            fcntl.ioctl(fd, EVIOCSFF, effect, True)
            effect_id = struct.unpack_from("<h", effect, 2)[0]
            os.write(fd, struct.pack("llHHi", 0, 0, EV_FF, effect_id, 1))
            if previous is not None:
                fcntl.ioctl(fd, EVIOCRMFF, previous)
            previous = effect_id
            at += force.ms / 1000
            _sleep_until(at)
    finally:
        os.close(fd)  # also stops and removes what this process uploaded


def _drive_windows(path: str, pattern: tuple[Force, ...]) -> None:
    import ctypes

    class Vibration(ctypes.Structure):
        _fields_ = [("left", ctypes.c_ushort), ("right", ctypes.c_ushort)]

    index = int(path.rsplit(":", 1)[1])
    set_state = ctypes.WinDLL("xinput1_4").XInputSetState
    at = time.monotonic()
    try:
        for force in pattern:
            set_state(index, ctypes.byref(Vibration(int(force.strong * 65535), int(force.weak * 65535))))
            at += force.ms / 1000
            _sleep_until(at)
    finally:
        set_state(index, ctypes.byref(Vibration(0, 0)))


class Rumble:
    def __init__(self, devices: Callable[[], list[str]], enabled: bool = True,
                 drive: Callable[[str, tuple[Force, ...]], None] | None = None) -> None:
        self.enabled = enabled
        self._devices = devices
        self._drive = drive or (_drive_windows if sys.platform == "win32" else _drive_linux)

    def play(self, tier: Tier, moment: str) -> list[threading.Thread]:
        pattern = PATTERNS.get((tier, moment))
        if not self.enabled or pattern is None:
            return []
        threads = [threading.Thread(target=self._run, args=(path, pattern), daemon=True, name="g2a-rumble")
                   for path in self._devices()]
        for t in threads:
            t.start()
        return threads

    def _run(self, path: str, pattern: tuple[Force, ...]) -> None:
        try:
            self._drive(path, pattern)
            log.info("rumble: %s", path)
        except Exception as exc:  # no motor, no permission, unplugged: the trophy goes on without it
            log.info("no rumble on %s: %s", path, exc)
