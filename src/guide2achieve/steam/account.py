"""Current Steam user and configured language."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import vdf

from guide2achieve.steam.registry import Reader, steam_value

STEAMID64_BASE = 76561197960265728


@dataclass(frozen=True)
class SteamUser:
    steamid64: int
    account_id: int
    persona: str


def _get_ci(d: dict, key: str, default=None):
    key = key.lower()
    for k, v in d.items():
        if k.lower() == key:
            return v
    return default


def current_user(root: Path) -> SteamUser | None:
    try:
        data = vdf.load((root / "config" / "loginusers.vdf").open(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return None
    users = _get_ci(data, "users") or {}
    candidates = []
    for sid, info in users.items():
        if not sid.isdigit() or not isinstance(info, dict):
            continue
        recent = str(_get_ci(info, "MostRecent", "0")) == "1"
        try:
            ts = int(_get_ci(info, "timestamp", "0"))
        except ValueError:
            ts = 0
        candidates.append((recent, ts, int(sid), str(_get_ci(info, "PersonaName", ""))))
    if not candidates:
        return None
    _, _, sid, persona = max(candidates)
    return SteamUser(steamid64=sid, account_id=sid - STEAMID64_BASE, persona=persona)


def steam_language(home: Path | None = None, reader: Reader | None = None) -> str:
    lang = steam_value("Language", reader)  # Windows; None on other platforms
    if lang:
        return str(lang)
    home = home or Path.home()
    try:
        node = vdf.load((home / ".steam" / "registry.vdf").open(encoding="utf-8"))
        for key in ("Registry", "HKCU", "Software", "Valve", "Steam", "language"):
            node = _get_ci(node, key)
        return str(node) if node else "english"
    except Exception:
        return "english"
