"""Running Steam game.

Linux: `reaper SteamLaunch AppId=N` processes in /proc.
Windows: the `RunningAppID` value Steam keeps in HKCU\\Software\\Valve\\Steam (0 = none).
"""

from __future__ import annotations

import sys
from pathlib import Path

from guide2achieve.steam.registry import Reader, steam_value


def _start_ticks(stat_text: str) -> int:
    # field 22 of /proc/<pid>/stat; the name (field 2) may contain spaces and parentheses
    rest = stat_text[stat_text.rindex(")") + 2:].split()
    return int(rest[19])


def windows_running_games(reader: Reader | None = None) -> list[tuple[int, int]]:
    """Steam records a single game and no start time, so the order is 0."""
    try:
        appid = int(steam_value("RunningAppID", reader) or 0)
    except (TypeError, ValueError):
        return []
    return [(appid, 0)] if appid > 0 else []


def running_games(proc: Path | None = None) -> list[tuple[int, int]]:
    if proc is None:
        if sys.platform == "win32":
            return windows_running_games()
        proc = Path("/proc")
    found: dict[int, int] = {}
    try:
        entries = list(proc.iterdir())
    except OSError:
        return []
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            args = (entry / "cmdline").read_bytes().split(b"\0")
            if b"SteamLaunch" not in args:
                continue
            appid = next(int(a[6:]) for a in args if a.startswith(b"AppId=") and a[6:].isdigit())
            start = _start_ticks((entry / "stat").read_text())
        except (OSError, StopIteration, ValueError, IndexError):
            continue
        found[appid] = max(start, found.get(appid, start))
    return sorted(found.items(), key=lambda kv: kv[1])


def current_game(proc: Path | None = None) -> int | None:
    games = running_games(proc)
    return games[-1][0] if games else None
