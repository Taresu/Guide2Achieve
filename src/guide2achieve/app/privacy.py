"""Remove user-requested local data before caches and databases are opened."""

from __future__ import annotations

import shutil
from pathlib import Path

_MARKER = "remove-local-data.pending"


def schedule_data_removal(config: Path) -> None:
    config.mkdir(parents=True, exist_ok=True)
    (config / _MARKER).touch()


def clear_pending_data(config: Path, cache: Path) -> bool:
    marker = config / _MARKER
    if not marker.is_file():
        return False
    (config / "steam_api_key").unlink(missing_ok=True)
    (config / "manual_progress.json").unlink(missing_ok=True)
    if cache.exists() or cache.is_symlink():
        shutil.rmtree(cache)
    marker.unlink()
    return True
