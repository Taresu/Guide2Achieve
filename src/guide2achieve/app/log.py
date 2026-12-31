"""Local app log: follows each achievement from detection to display."""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_NAME = "guide2achieve.log"
_MAX_BYTES = 512 * 1024


def setup_logging(path: Path) -> bool:
    """Starts the log file and records uncaught exceptions. If it can't be written, the app runs without a log."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        os.close(os.open(path, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600))  # readable by the owner only
        handler = RotatingFileHandler(path, maxBytes=_MAX_BYTES, backupCount=1, encoding="utf-8")
    except OSError:
        return False
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger = logging.getLogger("guide2achieve")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

    previous = sys.excepthook

    def hook(kind, value, tb) -> None:
        # started from the tray or at login, stderr goes nowhere: without this, errors in Qt slots vanish
        if not issubclass(kind, KeyboardInterrupt):
            logger.error("uncaught exception", exc_info=(kind, value, tb))
        previous(kind, value, tb)

    sys.excepthook = hook
    return True
