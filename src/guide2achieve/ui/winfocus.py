"""Windows: take keyboard focus from the game to the panel.

Windows only lets a process bring its own window to the front if it received the last user
input; a keyboard hook (pynput) or XInput don't count, and `activateWindow()` only flashes
the taskbar. Attaching our input queue to the foreground window's (AttachThreadInput)
allows SetForegroundWindow.
"""

from __future__ import annotations

import sys


def force_foreground(hwnd: int) -> bool:
    if sys.platform != "win32" or not hwnd:
        return False
    import ctypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    ours = kernel32.GetCurrentThreadId()
    theirs = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    attached = bool(theirs and theirs != ours and user32.AttachThreadInput(theirs, ours, True))
    try:
        user32.BringWindowToTop(hwnd)
        return bool(user32.SetForegroundWindow(hwnd))
    finally:
        if attached:
            user32.AttachThreadInput(theirs, ours, False)
