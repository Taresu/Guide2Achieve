"""Configurações persistidas em JSON no diretório padrão do SO."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from guide2achieve.services.http import atomic_write

APP_NAME = "Guide2Achieve"


@dataclass
class Settings:
    notifications_enabled: bool = True
    sound_enabled: bool = True
    volume: float = 0.8
    first_run_done: bool = False
    autostart: bool = False

    @classmethod
    def load(cls, path: Path) -> "Settings":
        try:
            raw = json.loads(path.read_text())
            known = {f.name for f in fields(cls)}
            return cls(**{k: v for k, v in raw.items() if k in known})
        except (OSError, ValueError, TypeError, AttributeError):
            return cls()

    def save(self, path: Path) -> None:
        atomic_write(path, json.dumps(asdict(self), indent=2).encode())


def _std(kind) -> Path:
    from PySide6.QtCore import QStandardPaths

    base = Path(QStandardPaths.writableLocation(kind))
    return base if base.name == APP_NAME else base / APP_NAME


def config_dir() -> Path:
    from PySide6.QtCore import QStandardPaths

    return _std(QStandardPaths.GenericConfigLocation)


def cache_dir() -> Path:
    from PySide6.QtCore import QStandardPaths

    return _std(QStandardPaths.GenericCacheLocation)
