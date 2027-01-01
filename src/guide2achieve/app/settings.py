"""Settings persisted as JSON in the OS standard directory."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from guide2achieve.services.http import atomic_write
from guide2achieve.strings import DEFAULT_LANGUAGE, LANGUAGES

APP_NAME = "Guide2Achieve"
DEFAULT_PAD_COMBO = (6, 3)  # Select + top button


def _valid_combo(combo) -> bool:
    return (isinstance(combo, list) and 2 <= len(combo) <= 4
            and all(isinstance(b, int) and not isinstance(b, bool) and 0 <= b <= 31 for b in combo)
            and len(set(combo)) == len(combo))


@dataclass
class Settings:
    notifications_enabled: bool = True
    sound_enabled: bool = True
    volume: float = 0.8
    vibration_enabled: bool = True
    click_details: bool = True  # clicking a notification opens the achievement
    platinum_surprise: bool = True  # a game finished before the app shows its Platinum once, when opened
    first_run_done: bool = False
    privacy_notice_seen: bool = False
    autostart: bool = False
    panel_hotkey: str = "<ctrl>+<shift>+a"
    pad_combo: list[int] = field(default_factory=lambda: list(DEFAULT_PAD_COMBO))
    reveal_hidden: bool = False
    pause_game: bool = True
    pause_key: str = "esc"
    pause_hold_ms: int = 200
    sala_geometry: str = ""
    language: str = "en"
    update_channel: str = ""   # "stable" or "testing"; empty = decided from how the app was installed
    update_branch: str = ""    # branch followed by the testing channel
    testing_sha: str = ""      # commit of the running test build, when the install URL doesn't say

    def __post_init__(self) -> None:
        if not _valid_combo(self.pad_combo):
            self.pad_combo = list(DEFAULT_PAD_COMBO)
        if self.language not in LANGUAGES:
            self.language = DEFAULT_LANGUAGE
        if self.update_channel not in ("", "stable", "testing"):
            self.update_channel = ""

    @classmethod
    def load(cls, path: Path) -> "Settings":
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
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
