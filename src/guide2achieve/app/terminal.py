"""The keys of the terminal the app was opened from."""

from __future__ import annotations

import signal
from collections.abc import Callable


def handle_terminal_keys(quit: Callable[[], None]) -> None:
    """Ctrl+C (and a request to end) closes the app the same way as the menu does.

    Ctrl+Z is ignored: it would pause the whole app, leaving the icon and any notification frozen on the
    screen, deaf even to Quit.
    """
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, lambda *_: quit())
    if hasattr(signal, "SIGTSTP"):  # not on Windows
        signal.signal(signal.SIGTSTP, lambda *_: None)  # unlike SIG_IGN, not inherited by what the app opens
