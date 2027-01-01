"""Restarts the app (tray "Restart" item) loading the latest code."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable

RESTART_ENV = "GUIDE2ACHIEVE_RESTART"

# Windows: a process detached from this one and without a console window
_DETACHED_PROCESS = 0x00000008
_CREATE_NEW_PROCESS_GROUP = 0x00000200


def _spawn_args(platform: str) -> tuple[list[str], dict]:
    if getattr(sys, "frozen", False):
        extra = ({"creationflags": _DETACHED_PROCESS | _CREATE_NEW_PROCESS_GROUP}
                 if platform == "win32" else {"start_new_session": True})
        return [sys.executable], extra
    if platform == "win32":
        from guide2achieve.app.autostart import gui_python

        return [gui_python(), "-P", "-m", "guide2achieve"], {
            "creationflags": _DETACHED_PROCESS | _CREATE_NEW_PROCESS_GROUP}
    # -P: modules never come from the current folder
    return [sys.executable, "-P", "-m", "guide2achieve"], {"start_new_session": True}


def restart_app(popen: Callable = subprocess.Popen, quit: Callable[[], None] | None = None,
                platform: str = sys.platform) -> bool:
    env = dict(os.environ)
    env[RESTART_ENV] = "1"
    args, extra = _spawn_args(platform)
    try:
        popen(args, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
              stderr=subprocess.DEVNULL, **extra)
    except Exception:
        return False
    if quit is None:
        from PySide6.QtWidgets import QApplication

        quit = QApplication.quit
    quit()
    return True


def is_restart() -> bool:
    return os.environ.get(RESTART_ENV) == "1"
