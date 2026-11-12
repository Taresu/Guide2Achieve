"""Jogo da Steam em execução (Linux): processos `reaper SteamLaunch AppId=N`."""

from __future__ import annotations

from pathlib import Path


def _start_ticks(stat_text: str) -> int:
    # campo 22 de /proc/<pid>/stat; o nome (campo 2) pode conter espaços e parênteses
    rest = stat_text[stat_text.rindex(")") + 2:].split()
    return int(rest[19])


def running_games(proc: Path = Path("/proc")) -> list[tuple[int, int]]:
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


def current_game(proc: Path = Path("/proc")) -> int | None:
    games = running_games(proc)
    return games[-1][0] if games else None
