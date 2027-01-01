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

from guide2achieve.core.tiers import Tier

log = logging.getLogger(__name__)

EV_FF, FF_RUMBLE = 0x15, 0x50
EVIOCSFF, EVIOCRMFF = 0x40304580, 0x40044581


@dataclass(frozen=True)
class Force:
    strong: float  # the heavy, low motor
    weak: float    # the light, buzzing one
    ms: int


FORCE = {Tier.GOLD: Force(0.9, 0.6, 350), Tier.PLATINUM: Force(1.0, 0.8, 650)}


def ff_rumble(strong: float, weak: float, ms: int) -> bytes:
    """struct ff_effect with a rumble; id -1 asks the kernel for a new slot."""
    return struct.pack("<HhHHHHH2xHH28x", FF_RUMBLE, -1, 0, 0, 0, ms, 0, int(strong * 65535), int(weak * 65535))


def _drive_linux(js_path: str, force: Force) -> None:
    import fcntl

    from guide2achieve.ui.evdev import event_node_for_js

    node = event_node_for_js(js_path)
    if node is None:
        return
    fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
    try:
        effect = bytearray(ff_rumble(force.strong, force.weak, force.ms))
        fcntl.ioctl(fd, EVIOCSFF, effect, True)
        effect_id = struct.unpack_from("<h", effect, 2)[0]
        try:
            os.write(fd, struct.pack("llHHi", 0, 0, EV_FF, effect_id, 1))
            time.sleep(force.ms / 1000 + 0.05)  # closing the device stops its effects
        finally:
            fcntl.ioctl(fd, EVIOCRMFF, effect_id)
    finally:
        os.close(fd)


def _drive_windows(path: str, force: Force) -> None:
    import ctypes

    class Vibration(ctypes.Structure):
        _fields_ = [("left", ctypes.c_ushort), ("right", ctypes.c_ushort)]

    index = int(path.rsplit(":", 1)[1])
    set_state = ctypes.WinDLL("xinput1_4").XInputSetState
    set_state(index, ctypes.byref(Vibration(int(force.strong * 65535), int(force.weak * 65535))))
    try:
        time.sleep(force.ms / 1000)
    finally:
        set_state(index, ctypes.byref(Vibration(0, 0)))


class Rumble:
    def __init__(self, devices: Callable[[], list[str]], enabled: bool = True,
                 drive: Callable[[str, Force], None] | None = None) -> None:
        self.enabled = enabled
        self._devices = devices
        self._drive = drive or (_drive_windows if sys.platform == "win32" else _drive_linux)

    def play(self, tier: Tier) -> list[threading.Thread]:
        force = FORCE.get(tier)
        if not self.enabled or force is None:
            return []
        threads = [threading.Thread(target=self._run, args=(path, force), daemon=True, name="g2a-rumble")
                   for path in self._devices()]
        for t in threads:
            t.start()
        return threads

    def _run(self, path: str, force: Force) -> None:
        try:
            self._drive(path, force)
            log.info("rumble: %s", path)
        except Exception as exc:  # no motor, no permission, unplugged: the trophy goes on without it
            log.info("no rumble on %s: %s", path, exc)
