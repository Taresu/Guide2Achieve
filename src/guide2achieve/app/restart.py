"""Reinicia o app (item "Reiniciar" da bandeja) carregando o código mais recente."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable

RESTART_ENV = "GUIDE2ACHIEVE_RESTART"


def restart_app(popen: Callable = subprocess.Popen, quit: Callable[[], None] | None = None) -> bool:
    env = dict(os.environ)
    env[RESTART_ENV] = "1"
    try:
        popen([sys.executable, "-m", "guide2achieve"], env=env, start_new_session=True,
              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        return False
    if quit is None:
        from PySide6.QtWidgets import QApplication

        quit = QApplication.quit
    quit()
    return True


def is_restart() -> bool:
    return os.environ.get(RESTART_ENV) == "1"
