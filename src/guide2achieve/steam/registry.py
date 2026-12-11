"""Steam values in the Windows registry (HKCU\\Software\\Valve\\Steam), read-only.

Outside Windows everything returns None, so callers don't need to check the platform.
"""

from __future__ import annotations

import sys
from collections.abc import Callable

STEAM_KEY = r"Software\Valve\Steam"

Reader = Callable[[str], object]


def _winreg_read(name: str) -> object:
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STEAM_KEY) as key:
        return winreg.QueryValueEx(key, name)[0]


def steam_value(name: str, reader: Reader | None = None) -> object | None:
    if reader is None:
        if sys.platform != "win32":
            return None
        reader = _winreg_read
    try:
        return reader(name)
    except OSError:  # key or value missing (Steam never ran for this user)
        return None
